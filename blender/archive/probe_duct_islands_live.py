import bpy, bmesh, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
bm=bmesh.new(); bm.from_mesh(h.data)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
wco=[mw@v.co for v in bm.verts]

def seedface():
    best=None
    for f in bm.faces:
        c=sum((wco[v.index] for v in f.verts), wco[0].__class__((0,0,0)))/len(f.verts)
        r=math.hypot(c.x-CX,c.y-CY)
        if r>48.0 and -2.0<c.z<1.0:
            b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
            if 88.0<b<92.0: return f.index
    return None

# full flood fill across the whole mesh, no radius restriction
start=seedface()
OUT={'seed_face':start}
seen={start}; stack=[start]; LIMIT=200000
while stack and len(seen)<LIMIT:
    c=stack.pop()
    for e in bm.faces[c].edges:
        for nf in e.link_faces:
            if nf.index not in seen:
                seen.add(nf.index); stack.append(nf.index)
OUT['component_faces']=len(seen)
OUT['flooded_whole_hull']= len(seen)>=LIMIT
vs=set()
for fi in seen: vs.update(v.index for v in bm.faces[fi].verts)
ps=[(math.hypot(wco[i].x-CX,wco[i].y-CY),
     math.degrees(math.atan2(wco[i].y-CY,wco[i].x-CX))%360, wco[i].z) for i in vs]
OUT['component']={'verts':len(vs),
  'r':[round(min(p[0] for p in ps),2),round(max(p[0] for p in ps),2)],
  'z':[round(min(p[2] for p in ps),2),round(max(p[2] for p in ps),2)]}

# full island census of the entire hull mesh
seen2=set(); islands=[]
for f in bm.faces:
    if f.index in seen2: continue
    st=[f.index]; seen2.add(f.index); comp=0
    while st:
        c=st.pop(); comp+=1
        for e in bm.faces[c].edges:
            for nf in e.link_faces:
                if nf.index not in seen2:
                    seen2.add(nf.index); st.append(nf.index)
    islands.append(comp)
islands.sort(reverse=True)
OUT['island_face_counts']=islands[:30]
OUT['island_total']=len(islands)
bm.free()
with open(ROOT+'recovery_review/duct_islands.json','w') as f: json.dump(OUT,f,indent=1)
print('ISLANDS OK')
