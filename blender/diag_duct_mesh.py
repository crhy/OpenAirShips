import bpy, bmesh, math, json
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
o=bpy.data.objects['Airship - Propulsion Duct 01']
mw=o.matrix_world
bm=bmesh.new(); bm.from_mesh(o.data)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
wco=[mw@v.co for v in bm.verts]
# connected components inside the duct mesh
seen=set(); comps=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f.index]; seen.add(f.index); c=[]
    while st:
        i=st.pop(); c.append(i)
        for e in bm.faces[i].edges:
            for nf in e.link_faces:
                if nf.index not in seen: seen.add(nf.index); st.append(nf.index)
    comps.append(c)
OUT={'components':[]}
for c in comps:
    vs=set()
    for fi in c: vs.update(v.index for v in bm.faces[fi].verts)
    rs=[math.hypot(wco[i].x-CX,wco[i].y-CY) for i in vs]
    zs=[wco[i].z for i in vs]
    OUT['components'].append({'faces':len(c),'verts':len(vs),
                              'r':[round(min(rs),2),round(max(rs),2)],
                              'z':[round(min(zs),2),round(max(zs),2)]})
# radial histogram of the big component
big=max(comps,key=len)
vs=set()
for fi in big: vs.update(v.index for v in bm.faces[fi].verts)
hist=defaultdict(int)
for i in vs: hist[round(math.hypot(wco[i].x-CX,wco[i].y-CY))]+=1
OUT['radial_hist_big']={str(k):v for k,v in sorted(hist.items())}
bm.free()
with open(ROOT+'recovery_review/duct_mesh_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('DUCT MESH OK')
