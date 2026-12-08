import bpy, bmesh, math, json, collections
from mathutils import Vector
CX,CY=0.923723,0.925320
def rr(v): return math.hypot(v.x-CX,v.y-CY)
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
out={}
for o in [o for o in bpy.data.objects if o.name.startswith(('Central Staircase'))]:
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    mw=o.matrix_world; seen=set(); parts=[]
    for f in bm.faces:
        if f.index in seen: continue
        stack=[f]; comp=[]; seen.add(f.index)
        while stack:
            g=stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        V=[mw@v.co for g in comp for v in g.verts]
        zs=[v.z for v in V]; rs=[rr(v) for v in V]
        m=collections.Counter(mats[g.material_index] for g in comp).most_common(1)[0][0]
        c=sum(V,Vector())/len(V)
        # support: ray down from just below the bottom
        bot=min(V,key=lambda v:v.z)
        h,l,n,i,ob,_=sc.ray_cast(dg,bot-Vector((0,0,0.005)),Vector((0,0,-1)),distance=5)
        gap=round(bot.z-l.z,2) if h else None
        parts.append(dict(n=len(comp),mat=m,z0=round(min(zs),2),z1=round(max(zs),2),r0=round(min(rs),2),r1=round(max(rs),2),gap=gap,below=ob.name[:30] if h else None))
    bm.free()
    kinds=collections.Counter((p['mat'],p['n']) for p in parts)
    dang=[p for p in parts if 'anister' in p['mat'] and p['z1']-p['z0']<3 and (p['gap'] is None or p['gap']>0.08)]
    out[o.name]=dict(parts=len(parts),kinds=kinds.most_common(6),dangling=len(dang),sample=dang[:6])
for k,v in out.items(): print('BAL',k,json.dumps(v,default=str))
