"""Issue #25: bar shelves/LEDs 'jagged in places'. The sweep followed a ray-measured (noisy) pipe profile.
Smooth the radial profile of each wrapped-shelving object along the bearing (+-1 deg window), moving
shelf boards and their LED strips together. Re-runnable (smoothing converges)."""
import bpy, math
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={}
for n in ('Bar - Wrapped Shelving','Lower Bar - Wrapped Shelving','Bar - Floating Counter','Lower Bar - Floating Counter','Bar - Counter LED','Lower Bar - Counter LED'):
    o=bpy.data.objects.get(n)
    if not o: continue
    mw=o.matrix_world; inv=mw.inverted()
    W=[mw@v.co for v in o.data.vertices]
    bins=defaultdict(list)
    for i,w in enumerate(W):
        a=math.degrees(math.atan2(w.y-CY,w.x-CX))%360
        bins[round(a/0.25)].append(i)
    keys=sorted(bins)
    mean={k:sum(math.hypot(W[i].x-CX,W[i].y-CY) for i in bins[k])/len(bins[k]) for k in keys}
    moved=0
    for k in keys:
        nb=[mean[j] for j in range(k-4,k+5) if j in mean]
        target=sum(nb)/len(nb); d=target-mean[k]
        if abs(d)<1e-4: continue
        for i in bins[k]:
            w=W[i]; r=math.hypot(w.x-CX,w.y-CY); s=(r+d)/r
            w2=w.copy(); w2.x=CX+(w.x-CX)*s; w2.y=CY+(w.y-CY)*s
            o.data.vertices[i].co=inv@w2; moved+=1
    o.data.update(); R[n]=moved
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('BARSMOOTH',R)
