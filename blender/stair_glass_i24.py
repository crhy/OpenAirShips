"""Issue #24: 'Bannister clean up. Make them all match or conform?' (+ round 4: 'I like the glass, lose
the banister maybe'). The spiral stairs' stainless baluster rails are replaced by the same language as
the stairwell openings: a continuous low-iron glass balustrade along each helix's outer edge, following
the stair pitch, with a brushed-steel top rail. A gap is left where each helix passes the main floor so
you can step off there. Re-runnable."""
import bpy, bmesh, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
import sys
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320; MF=-12.209
glass=bpy.data.materials['Stairwell - Balustrade Glass']
steel=bpy.data.materials['Stairwell - Brushed Steel Rail']
for o in [o for o in bpy.data.objects if o.name.startswith('Central Staircase') and o.name.endswith('Glass Balustrade')]:
    bpy.data.objects.remove(o,do_unlink=True)
stairs={1:[n for n in ('Central Staircase - Curved Segment B','Central Staircase - Curved Segment A','Central Staircase - Main Spiral')],
        2:[n for n in ('Central Staircase 02 - Curved Segment B','Central Staircase 02 - Curved Segment A','Central Staircase 02 - Main Spiral')]}
# 1) tread samples per helix (world space) BEFORE touching shared meshes
paths={}
for k,names in stairs.items():
    pts=[]
    for n in names:
        o=bpy.data.objects[n]; mw=o.matrix_world; mats=[s.material.name if s.material else '' for s in o.material_slots]
        tread={i for i,m in enumerate(mats) if 'Tread' in m}
        for p in o.data.polygons:
            if p.material_index in tread and (mw.to_3x3()@p.normal).z>0.9:
                c=mw@p.center
                pts.append((math.degrees(math.atan2(c.y-CY,c.x-CX)),c.z))
    pts.sort(key=lambda t:t[1])
    # unwrap angles so they increase monotonically along the climb
    un=[]; prev=None
    for a,z in pts:
        if prev is not None:
            while a-prev>180: a-=360
            while a-prev<-180: a+=360
        un.append((a,z)); prev=a
    # smooth pitch line: bin by 2 degrees, take the max tread top in each bin
    bins={}
    for a,z in un: b=round(a/2)*2; bins[b]=max(bins.get(b,-1e9),z)
    seq=sorted(bins.items())
    if seq[-1][1]<seq[0][1]: seq=seq[::-1]
    paths[k]=seq
# 2) remove the stainless baluster rails (shared meshes: once per mesh)
done=set()
for names in stairs.values():
    for n in names:
        o=bpy.data.objects[n]
        if o.data.name in done: continue
        done.add(o.data.name)
        mats=[s.material.name if s.material else '' for s in o.material_slots]
        rail={i for i,m in enumerate(mats) if 'anister' in m}
        bm=bmesh.new(); bm.from_mesh(o.data)
        dead=[f for f in bm.faces if f.material_index in rail]
        bmesh.ops.delete(bm,geom=dead,context='FACES')
        loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=loose,context='VERTS')
        bm.to_mesh(o.data); bm.free(); o.data.update()
# 3) glass ribbon + top rail along each helix's outer edge
R_G=9.43; H=1.0; out={}
col=bpy.data.collections['02 - Interior Architecture']
for k,seq in paths.items():
    # dense samples every 1 degree along the unwrapped angle, linear z between bins
    a0,a1=seq[0][0],seq[-1][0]; step=1.0 if a1>a0 else -1.0
    samples=[]; a=a0
    import bisect
    A=[s[0] for s in seq] if step>0 else [s[0] for s in seq][::-1]
    Z=[s[1] for s in seq] if step>0 else [s[1] for s in seq][::-1]
    while (a<=a1 if step>0 else a>=a1):
        j=max(1,min(len(A)-1,bisect.bisect_left(A,a)))
        t=(a-A[j-1])/max(1e-6,A[j]-A[j-1]); z=Z[j-1]+(Z[j]-Z[j-1])*max(0,min(1,t))
        samples.append((a,z)); a+=step
    runs=[[]]
    for a,z in samples:
        if MF-0.35<z<MF+0.9:                       # step-off gap at the main floor
            if runs[-1]: runs.append([])
            continue
        runs[-1].append((a,z))
    m=L.Mesh('Central Staircase %d - Glass Balustrade'%k); nseg=0
    for run in [r for r in runs if len(r)>2]:
        before=m._begin(); prevp=None
        vs=[]
        for a,z in run:
            ar=math.radians(a); x=CX+R_G*math.cos(ar); y=CY+R_G*math.sin(ar)
            vs.append((m.bm.verts.new((x,y,z+0.04)),m.bm.verts.new((x,y,z+H-0.06))))
        for (b0,t0),(b1,t1) in zip(vs,vs[1:]):
            m.bm.faces.new((b0,b1,t1,t0))
        m._finish(before,glass)
        # top rail: a round tube
        before=m._begin(); rings=[]
        for a,z in run:
            ar=math.radians(a); c=Vector((CX+R_G*math.cos(ar),CY+R_G*math.sin(ar),z+H-0.03))
            radv=Vector((math.cos(ar),math.sin(ar),0)); up=Vector((0,0,1))
            rings.append([m.bm.verts.new(c+(radv*math.cos(2*math.pi*q/12)+up*math.sin(2*math.pi*q/12))*0.022) for q in range(12)])
        for r0,r1 in zip(rings,rings[1:]):
            for q in range(12):
                p=(q+1)%12; m.bm.faces.new((r0[q],r1[q],r1[p],r0[p]))
        m.bm.faces.new(tuple(reversed(rings[0]))); m.bm.faces.new(tuple(rings[-1]))
        m._finish(before,steel); nseg+=1
    m.build(col,uv_scale=1.0,smooth_angle=40)
    out[k]={'z':(round(samples[0][1],2),round(samples[-1][1],2)),'deg':round(abs(a1-a0)),'runs':nseg}
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('STAIRGLASS',out)
