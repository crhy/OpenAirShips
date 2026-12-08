import bpy, json, math
from collections import Counter, defaultdict
from mathutils import Vector

ROOT='/media/rhy/data/OpenAirShipsBlender'
h=bpy.data.objects['Airship - Complete Exterior']
me=h.data
verts=[h.matrix_world@v.co for v in me.vertices]

# Connected-component summaries in world coordinates.
adj=defaultdict(list)
for e in me.edges:
    a,b=e.vertices; adj[a].append(b); adj[b].append(a)
unseen=set(range(len(me.vertices))); comps=[]; comp_of={}
while unseen:
    seed=unseen.pop(); stack=[seed]; ids=[seed]
    while stack:
        a=stack.pop()
        for b in adj[a]:
            if b in unseen: unseen.remove(b); stack.append(b); ids.append(b)
    ci=len(comps)
    for i in ids: comp_of[i]=ci
    comps.append(ids)
fc=Counter(); fm=defaultdict(Counter)
for p in me.polygons:
    ci=comp_of[p.vertices[0]]; fc[ci]+=1; fm[ci][p.material_index]+=1
summary=[]
for ci,ids in enumerate(comps):
    ps=[verts[i] for i in ids]
    lo=[min(v[k] for v in ps) for k in range(3)]; hi=[max(v[k] for v in ps) for k in range(3)]
    rs=[math.hypot(v.x-.923723,v.y-.925320) for v in ps]
    summary.append({'component':ci,'verts':len(ids),'faces':fc[ci],'lo':lo,'hi':hi,'r_min':min(rs),'r_max':max(rs),'materials':dict(fm[ci])})
summary.sort(key=lambda x:x['faces'],reverse=True)

objects=[]
for o in bpy.context.scene.objects:
    n=o.name.lower()
    if any(s in n for s in ('thrust','pipe','dyson','multiplier','deck')):
        if o.type=='MESH' and len(o.data.vertices):
            pts=[o.matrix_world@Vector(c) for c in o.bound_box]
            objects.append({'name':o.name,'lo':[min(v[k] for v in pts) for k in range(3)],'hi':[max(v[k] for v in pts) for k in range(3)]})

# Coarse census of upward/outward hull faces, enough to determine the skin band.
bins=Counter()
for p in me.polygons:
    c=h.matrix_world@p.center
    r=math.hypot(c.x-.923723,c.y-.925320)
    n=(h.matrix_world.to_3x3().inverted().transposed()@p.normal).normalized()
    zb=math.floor(c.z*2)/2
    rb=math.floor(r)
    if n.z>.08 and c.z>10:
        bins[(zb,rb,p.material_index)]+=1

report={'mesh_counts':[len(me.vertices),len(me.edges),len(me.polygons)],
        'materials':[m.name if m else None for m in me.materials],
        'components':summary[:80], 'matching_objects':objects,
        'upward_face_bins':[{'z':k[0],'r':k[1],'material':k[2],'faces':v} for k,v in sorted(bins.items())]}
with open(ROOT+'/recovery_review/solar_boundary_inspection.json','w') as f: json.dump(report,f,indent=2)
