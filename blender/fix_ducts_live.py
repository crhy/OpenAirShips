import bpy, bmesh, math, json, os
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
PIV=Vector((CX,CY,0.0))
R={'deleted':[],'created':[]}

hull=bpy.data.objects['Airship - Complete Exterior']
mw=hull.matrix_world
bm=bmesh.new(); bm.from_mesh(hull.data)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
wco=[mw@v.co for v in bm.verts]

# ---- island census --------------------------------------------------------
seen=set(); islands=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f.index]; seen.add(f.index); comp=[]
    while st:
        c=st.pop(); comp.append(c)
        for e in bm.faces[c].edges:
            for nf in e.link_faces:
                if nf.index not in seen:
                    seen.add(nf.index); st.append(nf.index)
    islands.append(comp)

def stats(comp):
    vs=set()
    for fi in comp: vs.update(v.index for v in bm.faces[fi].verts)
    ps=[(math.hypot(wco[i].x-CX,wco[i].y-CY),
         math.degrees(math.atan2(wco[i].y-CY,wco[i].x-CX))%360, wco[i].z) for i in vs]
    bear=[p[1] for p in ps]; ref=bear[0]
    unw=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref)))) for b in bear]
    return {'faces':len(comp),'verts':len(vs),'vset':vs,
            'rmin':min(p[0] for p in ps),'rmax':max(p[0] for p in ps),
            'zmin':min(p[2] for p in ps),'zmax':max(p[2] for p in ps),
            'centre':((min(unw)+max(unw))/2)%360}

info=[stats(c) for c in islands]
census=[{k:(round(v,2) if isinstance(v,float) else v) for k,v in s.items() if k!='vset'}
        for s in sorted(info,key=lambda s:-s['faces'])[:40]]
R['census_top40']=census

DUCT=[i for i,s in enumerate(info) if s['rmax']>45.0 and -5<s['zmin'] and s['zmax']<4]
ROTOR=[i for i,s in enumerate(info) if 36.0<s['rmax']<39.0 and s['rmin']>30.0
       and -5<s['zmin'] and s['zmax']<4 and s['faces']<100]
R['duct_islands']=[round(info[i]['centre'],2) for i in DUCT]
R['rotor_islands']=[round(info[i]['centre'],2) for i in ROTOR]

assert len(DUCT)==8, 'expected 8 duct rings, got %d' % len(DUCT)
assert len(ROTOR)==8, 'expected 8 rotors, got %d' % len(ROTOR)

# ---- pick the reference pair: the 90 deg duct (larger family) and its rotor --
def nearest(idxs, deg):
    return min(idxs, key=lambda i: abs(((info[i]['centre']-deg+180)%360)-180))
rd=nearest(DUCT,90.0); rr=nearest(ROTOR,90.0)
R['reference']={'duct_centre':round(info[rd]['centre'],3),'duct_faces':info[rd]['faces'],
                'rotor_centre':round(info[rr]['centre'],3),'rotor_faces':info[rr]['faces']}

# ---- build the reference assembly mesh, expressed about the craft axis ------
refverts=sorted(info[rd]['vset']|info[rr]['vset'])
remap={vi:n for n,vi in enumerate(refverts)}
mats=[m for m in hull.data.materials]
coords=[(wco[vi]-PIV)[:] for vi in refverts]
faces=[]; fmat=[]
for comp in (islands[rd], islands[rr]):
    for fi in comp:
        faces.append([remap[v.index] for v in bm.faces[fi].verts])
        fmat.append(bm.faces[fi].material_index)

me=bpy.data.meshes.new('Airship - Propulsion Duct Mesh')
me.from_pydata(coords,[],faces)
for m in mats: me.materials.append(m)
for p,mi in zip(me.polygons,fmat):
    p.material_index=mi
    p.use_smooth=True
me.update()

coll=bpy.data.collections.get('01 - Exterior Assembly') or bpy.context.scene.collection
made=[]
for k in range(8):
    ob=bpy.data.objects.new('Airship - Propulsion Duct %02d'%(k+1), me)
    ob.location=PIV
    ob.rotation_euler=(0.0,0.0,math.radians(45.0*k))
    coll.objects.link(ob)
    made.append(ob.name)
R['created']=made

# ---- delete the 16 old islands from the hull -------------------------------
doomed=set()
for i in DUCT+ROTOR:
    for fi in islands[i]: doomed.add(fi)
dv=set()
for i in DUCT+ROTOR: dv|=info[i]['vset']
R['deleted']={'faces':len(doomed),'verts':len(dv)}
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in doomed], context='FACES')
bm.to_mesh(hull.data); bm.free(); hull.data.update()
R['hull_after']={'verts':len(hull.data.vertices),'faces':len(hull.data.polygons)}

with open(ROOT+'recovery_review/duct_fix.json','w') as f: json.dump(R,f,indent=1)
print('DUCT FIX OK')
