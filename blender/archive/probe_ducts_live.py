import bpy, bmesh, math, json
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
bm=bmesh.new(); bm.from_mesh(h.data)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()

wco=[mw@v.co for v in bm.verts]
def pol(i):
    p=wco[i]; return math.hypot(p.x-CX,p.y-CY), math.degrees(math.atan2(p.y-CY,p.x-CX))%360, p.z

# radial histogram in the duct band, to find a clean separation radius
hist=defaultdict(int)
for i in range(len(wco)):
    r,b,z=pol(i)
    if -5.0<z<4.0 and r>30.0: hist[round(r,1)]+=1
OUT={'radial_hist_30_to_52':{str(k):v for k,v in sorted(hist.items())}}

# connected components of everything outside r=35.4 in that band
SEP=35.4
sel=set()
for f in bm.faces:
    rs=[pol(v.index) for v in f.verts]
    if all(-5.0<p[2]<4.0 for p in rs) and max(p[0] for p in rs)>SEP:
        sel.add(f.index)
OUT['seed_faces']=len(sel)

seen=set(); islands=[]
for fi in sel:
    if fi in seen: continue
    stack=[fi]; comp=[]
    seen.add(fi)
    while stack:
        c=stack.pop(); comp.append(c)
        for e in bm.faces[c].edges:
            for nf in e.link_faces:
                if nf.index in sel and nf.index not in seen:
                    seen.add(nf.index); stack.append(nf.index)
    islands.append(comp)

info=[]
for comp in islands:
    vs=set()
    for fi in comp: vs.update(v.index for v in bm.faces[fi].verts)
    ps=[pol(i) for i in vs]
    bear=[p[1] for p in ps]
    ref=bear[0]
    unw=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref)))) for b in bear]
    # does this island touch hull geometry inside SEP?
    touches=False
    for fi in comp:
        for e in bm.faces[fi].edges:
            for nf in e.link_faces:
                if nf.index not in sel: touches=True; break
    nonman=sum(1 for fi in comp for e in bm.faces[fi].edges if not e.is_manifold)
    info.append({'faces':len(comp),'verts':len(vs),
                 'centre_deg':round(((min(unw)+max(unw))/2)%360,2),
                 'span_deg':round(max(unw)-min(unw),2),
                 'r':[round(min(p[0] for p in ps),2),round(max(p[0] for p in ps),2)],
                 'z':[round(min(p[2] for p in ps),2),round(max(p[2] for p in ps),2)],
                 'welded_to_hull':touches,'nonmanifold_edge_refs':nonman})
info.sort(key=lambda d:d['centre_deg'])
OUT['islands']=info
OUT['island_count']=len(info)
bm.free()
with open(ROOT+'recovery_review/duct_probe.json','w') as f: json.dump(OUT,f,indent=1)
print('DUCT PROBE OK')
