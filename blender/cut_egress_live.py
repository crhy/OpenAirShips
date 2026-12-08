import bpy, bmesh, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={}

# existing opening -> mirrored opening (bearing + 180)
# (b0, b1, r_in, r_out, z_lo, z_hi)
SPECS=[('main_floor',      89.75, 120.50, 8.115, 9.337, -12.40, -12.18),
       ('main_floor_ceiling',166.00, 198.75, 8.115, 9.388,  -9.24,  -8.99),
       ('sun_deck',        282.00, 312.50, 8.115, 9.466,  17.70,  18.14)]

def sector(b0,b1,r_in,r_out,z_lo,z_hi,N=96,base=0):
    angs=[math.radians(b0+(b1-b0)*i/N) for i in range(N+1)]
    verts=[]
    for z in (z_lo,z_hi):
        for r in (r_in,r_out):
            for a in angs:
                verts.append((CX+r*math.cos(a),CY+r*math.sin(a),z))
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

V=[];F=[];R['cutters']=[]
for name,b0,b1,ri,ro,zl,zh in SPECS:
    nb0,nb1=b0+180.0,b1+180.0
    v,f=sector(nb0,nb1,ri,ro,zl,zh,base=len(V))
    V+=v; F+=f
    R['cutters'].append({'slab':name,'from':round(nb0%360,2),'to':round(nb1%360,2),
                         'r':[ri,ro],'z':[zl,zh]})

me=bpy.data.meshes.new('Temporary second stairwell egress cutter')
me.from_pydata(V,[],F); me.update()
bm=bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(me); bm.free()
cut=bpy.data.objects.new('Temporary second stairwell egress cutter',me)
bpy.context.scene.collection.objects.link(cut)

h=bpy.data.objects['Airship - Complete Exterior']
before=len(h.data.polygons)
backup=h.data.copy(); backup.use_fake_user=True
try:
    bpy.ops.object.select_all(action='DESELECT')
    h.select_set(True); bpy.context.view_layer.objects.active=h
    mod=h.modifiers.new('Second stairwell egress','BOOLEAN')
    mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cut
    bpy.ops.object.modifier_apply(modifier=mod.name)
    after=len(h.data.polygons)
    assert before*0.97<after<before*1.06, 'unexpected topology change %d -> %d'%(before,after)
    assert all(math.isfinite(t) for v in h.data.vertices for t in v.co)
    R['hull']={'faces_before':before,'faces_after':after,
               'verts_after':len(h.data.vertices)}
    backup.use_fake_user=False
    bpy.data.meshes.remove(backup)
except Exception:
    h.data=backup
    raise
finally:
    bpy.data.objects.remove(cut,do_unlink=True)
    if me.users==0: bpy.data.meshes.remove(me)

with open(ROOT+'recovery_review/egress_cut.json','w') as f: json.dump(R,f,indent=1)
print('EGRESS OK')
