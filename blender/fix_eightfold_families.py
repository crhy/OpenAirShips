"""Unify the two remaining eight-fold families on the hull the same way the
thruster ducts were: keep one reference segment, array it on exact 45 degree
spacing, and lift the family out of the hull mesh into named objects."""
import bpy, bmesh, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
PIV=Vector((CX,CY,0.0))
R={'families':[]}

hull=bpy.data.objects['Airship - Complete Exterior']
mw=hull.matrix_world

FAMILIES=[{'label':'Sun Deck Core Ring','zmin':20.20,'zmax':20.80,'rmin':7.90,'rmax':8.50,
           'prefix':'Airship - Sun Deck Core Segment'},
          {'label':'Lower Core Ring','zmin':-21.95,'zmax':-21.35,'rmin':7.95,'rmax':8.50,
           'prefix':'Airship - Lower Core Segment'}]

def census(bm, wco):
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
    return islands

for fam in FAMILIES:
    bm=bmesh.new(); bm.from_mesh(hull.data)
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    wco=[mw@v.co for v in bm.verts]
    islands=census(bm, wco)
    picked=[]
    for comp in islands:
        vs=set()
        for fi in comp: vs.update(v.index for v in bm.faces[fi].verts)
        ps=[(math.hypot(wco[i].x-CX,wco[i].y-CY), wco[i].z,
             math.degrees(math.atan2(wco[i].y-CY,wco[i].x-CX))%360) for i in vs]
        rr=[p[0] for p in ps]; zz=[p[1] for p in ps]
        if not (fam['zmin']<min(zz) and max(zz)<fam['zmax']): continue
        if not (fam['rmin']<min(rr) and max(rr)<fam['rmax']): continue
        if len(comp)>4000: continue
        bear=[p[2] for p in ps]; ref=bear[0]
        unw=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref))))
             for b in bear]
        picked.append({'comp':comp,'vset':vs,'centre':((min(unw)+max(unw))/2)%360,'faces':len(comp)})
    # each ring carries two interleaved sub-families; split them by face count
    groups=[]
    for seg in sorted(picked, key=lambda d: d['faces']):
        for g in groups:
            if abs(seg['faces']-g[0]['faces']) <= max(60, 0.12*g[0]['faces']):
                g.append(seg); break
        else:
            groups.append([seg])
    entry={'label':fam['label'],'islands':len(picked),
           'groups':[{'count':len(g),'faces':[x['faces'] for x in g]} for g in groups],
           'done':[]}
    coll=bpy.data.collections.get('01 - Exterior Assembly') or bpy.context.scene.collection
    doomed=set()
    for gi,g in enumerate(groups):
        if len(g)!=8:
            entry['done'].append({'group':gi,'action':'skipped','count':len(g)}); continue
        ordered=sorted(g, key=lambda d:d['faces'])
        refseg=ordered[len(ordered)//2]
        verts=sorted(refseg['vset'])
        remap={vi:n for n,vi in enumerate(verts)}
        coords=[(wco[vi]-PIV)[:] for vi in verts]
        faces=[[remap[v.index] for v in bm.faces[fi].verts] for fi in refseg['comp']]
        fmat=[bm.faces[fi].material_index for fi in refseg['comp']]
        me=bpy.data.meshes.new('%s %d Mesh'%(fam['prefix'],gi+1))
        me.from_pydata(coords,[],faces)
        for m in hull.data.materials: me.materials.append(m)
        for pp,mi in zip(me.polygons,fmat):
            pp.material_index=mi; pp.use_smooth=True
        me.update()
        try: me.set_sharp_from_angle(angle=math.radians(35.0))
        except Exception: pass
        made=[]
        for k in range(8):
            nm='%s %d-%02d'%(fam['prefix'],gi+1,k+1)
            old=bpy.data.objects.get(nm)
            if old: bpy.data.objects.remove(old, do_unlink=True)
            ob=bpy.data.objects.new(nm, me)
            ob.location=PIV
            ob.rotation_euler=(0.0,0.0,math.radians(45.0*k))
            coll.objects.link(ob); made.append(nm)
        for seg in g: doomed.update(seg['comp'])
        entry['done'].append({'group':gi,'action':'replaced','reference_faces':refseg['faces'],
                              'reference_centre':round(refseg['centre'],3),'created':len(made)})
    if doomed:
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in doomed], context='FACES')
        bm.to_mesh(hull.data); hull.data.update()
        entry['hull_faces_now']=len(hull.data.polygons)
    bm.free()
    R['families'].append(entry)

with open(ROOT+'recovery_review/eightfold_families.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Metric Scale.blend')
print('FAMILIES OK')
