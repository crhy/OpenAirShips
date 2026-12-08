import bpy,bmesh,math,json,os
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
h=bpy.data.objects['Airship - Complete Exterior']
assert not h.get('flush_stair_cutout_v1'), 'Already trimmed'
if not os.path.exists(ROOT+'/AirShip - Before Flush Stair Cutout.blend'):
 bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Before Flush Stair Cutout.blend',copy=True)
c=Vector((.923723,.925320))
def angle(p):return math.atan2(p.y-c.y,p.x-c.x)
vs=[h.matrix_world@v.co for v in h.data.vertices]
a0=angle(vs[599679]);a1=angle(vs[599560])
# Follow the actual straight wall facets, not a smooth approximate circle.
ring=sorted((angle(p),p.copy()) for p in vs if abs(p.z-18.04869461)<.00001 and 8.342< (p.xy-c).length<8.345)
assert len(ring)==128, len(ring)
def at(a):
 d=Vector((math.cos(a),math.sin(a)))
 for (aa,p),(bb,q) in zip(ring,ring[1:]):
  if aa<=a<=bb:
   p=p.xy-c;q=q.xy-c;e=q-p
   cross=lambda u,v:u.x*v.y-u.y*v.x
   return c+d*(cross(p,e)/cross(d,e))
 raise ValueError(a)
inner=[at(a0)]+[p.xy for a,p in ring if a0<a<a1]+[at(a1)]
# Only remove the wall-side lip. Outer edge lies entirely inside existing opening.
outer=[c+Vector((math.cos(a),math.sin(a)))*8.65 for a in [a1-(a1-a0)*i/32 for i in range(33)]]
outline=inner+outer
n=len(outline)
verts=[(p.x,p.y,z) for z in [17.80,18.04870] for p in outline]
faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
me=bpy.data.meshes.new('Temporary cutout trimming volume')
me.from_pydata(verts,[],faces);me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
cut=bpy.data.objects.new('Temporary cutout trimming volume',me);bpy.context.scene.collection.objects.link(cut)
backup=h.data.copy()
before=len(h.data.polygons)
try:
 bpy.ops.object.select_all(action='DESELECT');h.select_set(True);bpy.context.view_layer.objects.active=h
 mod=h.modifiers.new('Flush wall-side stair cutout','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cut
 bpy.ops.object.modifier_apply(modifier=mod.name)
 assert before*.99<len(h.data.polygons)<before*1.01, 'Unexpected topology change'
 assert all(math.isfinite(t) for v in h.data.vertices for t in v.co)
except:
 h.data=backup
 raise
finally:
 bpy.data.objects.remove(cut,do_unlink=True)
 if me.users==0:bpy.data.meshes.remove(me)
h['flush_stair_cutout_v1']=True
with open(ROOT+'/recovery_review/flush_cutout_report.json','w') as f:json.dump({'faces_before':before,'faces_after':len(h.data.polygons),'angle_degrees':[math.degrees(a0),math.degrees(a1)],'wall_contour':[list(p) for p in inner],'stairs_and_railings':'unchanged'},f,indent=2)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Flush Stair Cutout.blend')
