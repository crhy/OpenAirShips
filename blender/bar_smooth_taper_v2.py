"""Bar shelving/counters v2: restore from the pre-#25 backup, then per band (loose part):
 1) smooth the band's back-edge radius along the bearing (+-1 deg) and shift the whole band cross-section
    with it (constant depth, no waves); 2) ease the front edge back to the pipe over the last 0.6 m."""
import bpy, bmesh, math
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
NAMES=['Bar - Wrapped Shelving','Lower Bar - Wrapped Shelving','Bar - Floating Counter','Lower Bar - Floating Counter','Bar - Counter LED','Lower Bar - Counter LED']
with bpy.data.libraries.load(ROOT+'AirShip - Structural Complete.pre_i25.blend') as (src,dst):
    dst.meshes=[bpy.data.objects[n].data.name for n in NAMES]
for n,me in zip(NAMES,dst.meshes):
    o=bpy.data.objects[n]; o.data=me; o.pop('i25_taper',None)
R={}
for n in NAMES:
    if 'Counter' in n: continue            # counters stay exactly as built (multi-strip)
    o=bpy.data.objects[n]; mw=o.matrix_world; inv=mw.inverted()
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); parts=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        q=[f0]; seen.add(f0.index); fs=[]
        while q:
            f=q.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); q.append(g)
        parts.append(list({v for f in fs for v in f.verts}))
    moved=0
    for vs in parts:
        W={v:mw@v.co for v in vs}
        a_ref=math.degrees(math.atan2(W[vs[0]].y-CY,W[vs[0]].x-CX))
        A={v:a_ref+((math.degrees(math.atan2(W[v].y-CY,W[v].x-CX))-a_ref+180)%360-180) for v in vs}
        a0=min(A.values()); a1=max(A.values()); rmean=sum(math.hypot(w.x-CX,w.y-CY) for w in W.values())/len(W)
        span=math.radians(a1-a0)*rmean
        if span<2.5: continue
        bins=defaultdict(list)
        for v in vs: bins[round(A[v]/0.25)].append(v)
        keys=sorted(bins); back={k:max(math.hypot(W[v].x-CX,W[v].y-CY) for v in bins[k]) for k in keys}
        for k in keys:
            nb=[back[j] for j in range(k-4,k+5) if j in back]; sb=sum(nb)/len(nb); d=sb-back[k]
            a=k*0.25; dist=min(a-a0,a1-a)*math.pi/180*rmean
            t=min(1.0,dist/0.6); ease=0.5-0.5*math.cos(math.pi*t) if ('LED' not in n and 'Counter' not in n) else 1.0
            for v in bins[k]:
                w=W[v]; r=math.hypot(w.x-CX,w.y-CY)
                r1=r+d                                            # smoothed, depth kept
                r2=sb-(sb-r1)*max(0.04,ease)                      # taper toward the back edge at the ends
                s=r2/r; w2=w.copy(); w2.x=CX+(w.x-CX)*s; w2.y=CY+(w.y-CY)*s
                v.co=inv@w2; moved+=1
    bm.to_mesh(o.data); bm.free(); o.data.update(); R[n]=moved
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('BARV2',R)
