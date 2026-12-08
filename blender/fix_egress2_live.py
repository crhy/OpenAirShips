import bpy, bmesh, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={}

def sector(b0,b1,r_in,r_out,z_lo,z_hi,N=96,base=0):
    angs=[math.radians(b0+(b1-b0)*i/N) for i in range(N+1)]
    verts=[]
    for z in (z_lo,z_hi):
        for r in (r_in,r_out):
            for a in angs: verts.append((CX+r*math.cos(a),CY+r*math.sin(a),z))
    def I(l,s,i): return base+l*2*(N+1)+s*(N+1)+i
    faces=[]
    for i in range(N):
        faces.append([I(0,0,i),I(0,0,i+1),I(0,1,i+1),I(0,1,i)])
        faces.append([I(1,0,i),I(1,1,i),I(1,1,i+1),I(1,0,i+1)])
        faces.append([I(0,0,i),I(1,0,i),I(1,0,i+1),I(0,0,i+1)])
        faces.append([I(0,1,i),I(0,1,i+1),I(1,1,i+1),I(1,1,i)])
    faces.append([I(0,0,0),I(0,1,0),I(1,1,0),I(1,0,0)])
    faces.append([I(0,0,N),I(1,0,N),I(1,1,N),I(0,1,N)])
    return verts,faces

# ---- deeper re-cut of the ceiling remnant, inner band only ------------------
V,F=sector(346.0,378.75,8.115,8.60,-9.60,-8.70)
me=bpy.data.meshes.new('Temporary ceiling remnant cutter')
me.from_pydata(V,[],F); me.update()
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.to_mesh(me); bm.free()
cut=bpy.data.objects.new('Temporary ceiling remnant cutter',me)
bpy.context.scene.collection.objects.link(cut)

h=bpy.data.objects['Airship - Complete Exterior']
before=len(h.data.polygons)
backup=h.data.copy(); backup.use_fake_user=True
try:
    bpy.ops.object.select_all(action='DESELECT')
    h.select_set(True); bpy.context.view_layer.objects.active=h
    mod=h.modifiers.new('Ceiling remnant','BOOLEAN')
    mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cut
    bpy.ops.object.modifier_apply(modifier=mod.name)
    after=len(h.data.polygons)
    assert before*0.97<after<before*1.06, 'unexpected %d -> %d'%(before,after)
    assert all(math.isfinite(t) for v in h.data.vertices for t in v.co)
    R['ceiling_recut']={'before':before,'after':after}
    backup.use_fake_user=False; bpy.data.meshes.remove(backup)
except Exception:
    h.data=backup; raise
finally:
    bpy.data.objects.remove(cut,do_unlink=True)
    if me.users==0: bpy.data.meshes.remove(me)

# ---- clear garden objects from the new sun deck opening ---------------------
B0,B1,RI,RO=101.5,133.0,8.05,9.55
cleared=[]
for name in ['Meadow - Dense fine grass blade clusters',
             'Meadow - Organic tree and vine planting beds',
             'Meandering meadow knolls - tile path reveal']:
    o=bpy.data.objects.get(name)
    if not o: continue
    mwo=o.matrix_world
    bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    doomed=[]
    for f in bm.faces:
        c=mwo@f.calc_center_median()
        if c.z<17.0: continue
        r=math.hypot(c.x-CX,c.y-CY)
        if not (RI<r<RO): continue
        b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
        if B0<=b<=B1: doomed.append(f)
    n=len(doomed)
    if n:
        bmesh.ops.delete(bm,geom=doomed,context='FACES')
        loose=[v for v in bm.verts if not v.link_faces]
        if loose: bmesh.ops.delete(bm,geom=loose,context='VERTS')
        bm.to_mesh(o.data); o.data.update()
    bm.free()
    cleared.append({'object':name,'faces_removed':n,'faces_left':len(o.data.polygons)})
R['garden_cleared']=cleared
with open(ROOT+'recovery_review/egress_fix2.json','w') as f: json.dump(R,f,indent=1)
print('FIX2 OK')
