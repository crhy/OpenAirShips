"""Walk test: a UE-sized capsule (r 0.34, 1.92 tall, max step 0.45) climbs each helix from the lower deck
to the sun deck along r 8.65 / 8.9 / 9.15 and then walks 3 m onto the deck. Reports every blocked step
and the blocking object. Foliage is excluded (walk-through in UE)."""
import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
CX,CY=0.923723,0.925320
FOLIAGE=('palm','Palm','Orchard','Jungle','Sun Deck Tree','Sun Deck Palm','Meadow - Dense','grass','Grass','Plant','plant','Potted','vines','Vine','arbor','Strawberr','Calathea','Pachira')
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
Vs=[];Fs=[];owner=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.visible_get() or any(k in o.name for k in FOLIAGE): continue
    if any(c.name.startswith(('_Asset','PH Template','90 - Environment')) for c in o.users_collection): continue
    mw=o.matrix_world
    bb=[mw@Vector(c) for c in o.bound_box]
    if max(v.z for v in bb)<-15.6 or min(v.z for v in bb)>21: continue
    if min(math.hypot(v.x-CX,v.y-CY) for v in bb)>13 and max(math.hypot(v.x-CX,v.y-CY) for v in bb)>13 and o.name!='Airship - Complete Exterior': continue
    ev=o.evaluated_get(dg); me=ev.to_mesh()
    base=len(Vs)
    W=[mw@v.co for v in me.vertices]
    keep=set(i for i,w in enumerate(W) if 6.5<math.hypot(w.x-CX,w.y-CY)<12.5 and -15.6<w.z<21)
    idx={}
    for p in me.polygons:
        if not any(i in keep for i in p.vertices): continue
        f=[]
        for i in p.vertices:
            if i not in idx: idx[i]=len(Vs); Vs.append(W[i])
            f.append(idx[i])
        Fs.append(f); owner.append(o.name)
    ev.to_mesh_clear()
bvh=BVHTree.FromPolygons(Vs,Fs)
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def floor_at(p,ztop):
    h,l,n,i,ob,_=sc.ray_cast(dg,Vector((p.x,p.y,ztop)),Vector((0,0,-1)),distance=3.0)
    while h and any(k in ob.name for k in FOLIAGE):
        h,l,n,i,ob,_=sc.ray_cast(dg,l-Vector((0,0,0.01)),Vector((0,0,-1)),distance=3.0)
    return (l.z,ob.name) if h else (None,None)
report={}
for k,names in ((1,['Central Staircase - Curved Segment B','Central Staircase - Curved Segment A','Central Staircase - Main Spiral']),
                (2,['Central Staircase 02 - Curved Segment B','Central Staircase 02 - Curved Segment A','Central Staircase 02 - Main Spiral'])):
    tp=[]
    for n in names:
        o=bpy.data.objects[n]; mw=o.matrix_world; mats=[s.material.name if s.material else '' for s in o.material_slots]
        for p in o.data.polygons:
            if 'Tread' in mats[p.material_index] and (mw.to_3x3()@p.normal).z>0.9:
                c=mw@p.center; tp.append((math.degrees(math.atan2(c.y-CY,c.x-CX)),c.z))
    tp.sort(key=lambda t:t[1])
    un=[];prev=None
    for a,z in tp:
        if prev is not None:
            while a-prev>180: a-=360
            while a-prev<-180: a+=360
        un.append((a,z)); prev=a
    a0,a1=un[0][0],un[-1][0]; step=1.0 if a1>a0 else -1.0
    issues=[]
    for lane in (8.65,8.9,9.15):
        prev_f=None; a=a0; nsteps=0
        while (a<=a1+step*18 if step>0 else a>=a1+step*18):
            # expected climb height: nearest tread sample
            zexp=min(un,key=lambda t:abs(t[0]-a))[1] if (a-a1)*step<=0 else un[-1][1]
            p=P(a,lane,0)
            f,fo=floor_at(p,zexp+0.6)
            if f is None: issues.append(('NO FLOOR',lane,round(a%360,1),round(zexp,2))); a+=step; continue
            if prev_f is not None and f-prev_f>0.45: issues.append(('STEP TOO HIGH',lane,round(a%360,1),round(f-prev_f,2),fo[:30]))
            for hz in [0.5+0.2*i for i in range(8)]:
                c=Vector((p.x,p.y,f+hz))
                loc,nrm,idx,dist=bvh.find_nearest(c,0.34)
                if loc is not None:
                    issues.append(('BLOCKED',lane,round(a%360,1),round(f,2),round(hz,1),owner[idx][:40])); break
            prev_f=f; a+=step*0.5; nsteps+=1
    # summarise
    agg={}
    for it in issues:
        key=(it[0],it[-1] if it[0]!='NO FLOOR' else '')
        agg.setdefault(key,[]).append(it[1:4])
    report['helix %d'%k]={'%s | %s'%kk:(len(v),v[:3]) for kk,v in agg.items()}
print('WALKTEST',json.dumps(report,indent=0))
