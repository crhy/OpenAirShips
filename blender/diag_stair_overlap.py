import bpy, bmesh, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
o=bpy.data.objects['Central Staircase - Main Spiral']
bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
w=[o.matrix_world@v.co for v in bm.verts]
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
info=[]
for c in comps:
    vs=set()
    for fi in c: vs.update(v.index for v in bm.faces[fi].verts)
    rs=[math.hypot(w[i].x-CX,w[i].y-CY) for i in vs]
    zs=[w[i].z for i in vs]
    bs=sorted({round(math.degrees(math.atan2(w[i].y-CY,w[i].x-CX))%360/10)*10 for i in vs})
    info.append({'faces':len(c),'verts':len(vs),
                 'r':[round(min(rs),2),round(max(rs),2)],
                 'z':[round(min(zs),2),round(max(zs),2)],
                 'bearing_buckets':len(bs),'spans_full_circle':len(bs)>=34})
info.sort(key=lambda d:-d['faces'])
OUT={'component_count':len(comps),'components':info[:12],
     'full_circle_components':[x for x in info if x['spans_full_circle']][:8]}
bm.free()
with open(ROOT+'recovery_review/stair_components.json','w') as f: json.dump(OUT,f,indent=1)
print('STAIR DIAG OK comps',len(comps))
