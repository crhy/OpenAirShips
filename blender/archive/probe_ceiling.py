import bpy, math, sys
from collections import defaultdict
CX,CY=0.923723,0.925320
A0,A1,Z0,Z1=[float(x) for x in sys.argv[sys.argv.index('--')+1:]]
st=defaultdict(lambda:[0,1e9,-1e9,1e9,-1e9,0])
for o in bpy.data.objects:
    if o.type!='MESH' or not o.visible_get(): continue
    mw=o.matrix_world; R3=mw.to_3x3()
    for p in o.data.polygons:
        c=mw@p.center
        if not (Z0<c.z<Z1): continue
        a=math.degrees(math.atan2(c.y-CY,c.x-CX))
        if not (A0<a<A1): continue
        n=(R3@p.normal).normalized()
        s=st[o.name]; s[0]+=1; r=math.hypot(c.x-CX,c.y-CY)
        s[1]=min(s[1],c.z); s[2]=max(s[2],c.z); s[3]=min(s[3],r); s[4]=max(s[4],r); s[5]+=(n.z<-0.5)
for k,v in sorted(st.items(),key=lambda t:-t[1][0])[:40]:
    print('PC %-50s n%-6d z %.3f..%.3f r %.2f..%.2f down%d'%(k[:50],v[0],v[1],v[2],v[3],v[4],v[5]))
