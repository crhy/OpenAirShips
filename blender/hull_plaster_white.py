"""Hull duct piers: faces left in 'OP - Bone Lime Plaster' (greige) beside 'Structure - Duct White'
made the sawtooth on the main-deck tubes. All hull faces in that plaster -> duct white."""
import bpy, sys, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
ex=bpy.data.objects['Airship - Complete Exterior']
names=[s.material.name if s.material else '' for s in ex.material_slots]
white=names.index('Structure - Duct White'); plaster=[i for i,n in enumerate(names) if 'Bone Lime Plaster' in n]
n=0
for p in ex.data.polygons:
    if p.material_index in plaster: p.material_index=white; n+=1
ex.data.update()
# bass: drop stray scan fragments (mesh pieces well away from the instrument)
b=bpy.data.objects.get('Studio - 1967 Baldwin Bass'); k=0
if b:
    ms=[m for m in G.hier(b) if m.type=='MESH']
    allp=[m.matrix_world@v.co for m in ms for v in m.data.vertices]; c=sum(allp,Vector())/len(allp)
    H=max(p.z for p in allp)-min(p.z for p in allp)
    import bmesh
    for m in ms:
        bm=bmesh.new(); bm.from_mesh(m.data); mw=m.matrix_world; seen=set(); dead=[]
        for f0 in bm.faces:
            if f0.index in seen: continue
            q=[f0]; seen.add(f0.index); fs=[]
            while q:
                f=q.pop(); fs.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen: seen.add(g.index); q.append(g)
            cc=sum((mw@f.calc_center_median() for f in fs),Vector())/len(fs)
            if (Vector((cc.x,cc.y))-Vector((c.x,c.y))).length>0.30*H or (len(fs)<400 and cc.z<min(p.z for p in allp)+0.06*H): dead+=fs
        bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(m.data); bm.free(); m.data.update(); k+=len(dead)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PLASTERWHITE faces',n,'bass scraps',k)
