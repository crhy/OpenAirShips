"""Issue #25: 'Bar and shelves should smoothly taper back to the thrust pipe, not just end abruptly.'
Each shelf / counter band (loose part) on both bars: over the last 0.6 m at each end the front edge
eases back to the pipe-side (back) edge. Run once (tagged)."""
import bpy, bmesh, math
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
TAPER=0.6
R={}
for n in ('Bar - Wrapped Shelving','Lower Bar - Wrapped Shelving','Bar - Floating Counter','Lower Bar - Floating Counter'):
    o=bpy.data.objects.get(n)
    if not o or o.get('i25_taper'): continue
    mw=o.matrix_world; inv=mw.inverted()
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
        A={v:math.degrees(math.atan2(W[v].y-CY,W[v].x-CX)) for v in vs}
        a_ref=next(iter(A.values()))
        for v in vs: A[v]=a_ref+((A[v]-a_ref+180)%360-180)
        a0=min(A.values()); a1=max(A.values())
        rmean=sum(math.hypot(w.x-CX,w.y-CY) for w in W.values())/len(W)
        span=math.radians(a1-a0)*rmean
        if span<2.5: continue                       # posts / small parts: leave
        bins=defaultdict(list)
        for v in vs: bins[round(A[v]/0.25)].append(v)
        for k,bvs in bins.items():
            back=max(math.hypot(W[v].x-CX,W[v].y-CY) for v in bvs)
            a=k*0.25; dist=min(a-a0,a1-a)*math.pi/180*rmean
            if dist>=TAPER: continue
            t=dist/TAPER; e=0.5-0.5*math.cos(math.pi*t)
            for v in bvs:
                w=W[v]; r=math.hypot(w.x-CX,w.y-CY)
                nr=back-(back-r)*max(0.04,e)
                s=nr/r; w2=w.copy(); w2.x=CX+(w.x-CX)*s; w2.y=CY+(w.y-CY)*s
                v.co=inv@w2; moved+=1
    bm.to_mesh(o.data); bm.free(); o.data.update(); o['i25_taper']=True; R[n]=moved
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('BARTAPER',R)
