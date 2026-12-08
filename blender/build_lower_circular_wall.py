import bpy,bmesh,math,json
from mathutils import Vector

NAME='Lower Deck - Circular Interior Wall'
if bpy.data.objects.get(NAME): raise RuntimeError('Wall already exists; refusing duplicate')
cx,cy=.923723,.925320
floor=-15.393437385559082
ceiling=-12.3344
radius=13.62388
thickness=.15
door_width,door_height=1.2,2.1
inner=radius-thickness
# Derive doorway bearings from each real window's exterior perimeter.
centers=[]
for k in range(1,9):
    o=bpy.data.objects[f'Lower Deck Glass Window {k:02d}']
    # The linked pane is symmetric about the midpoint of its angular extent.
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    bearings=[math.atan2(p.y-cy,p.x-cx) for p in pts]
    ref=bearings[0]
    unwrap=[ref+math.atan2(math.sin(a-ref),math.cos(a-ref)) for a in bearings]
    centers.append(((min(unwrap)+max(unwrap))/2)%(2*math.pi))
half=math.asin(door_width/(2*inner))
angles=sorted(set([2*math.pi*i/720 for i in range(720)]+[(a+s*half)%(2*math.pi) for a in centers for s in [-1,1]]))
n=len(angles)
zs=[floor,floor+door_height,ceiling]
occupied={}
for i,a in enumerate(angles):
    b=angles[(i+1)%n]
    if b<a:b+=2*math.pi
    mid=(a+b)/2
    doorway=any(abs(math.atan2(math.sin(mid-c),math.cos(mid-c)))<half for c in centers)
    occupied[i,0]=not doorway
    occupied[i,1]=True
verts=[(cx+r*math.cos(a),cy+r*math.sin(a),z) for r in [inner,radius] for z in zs for a in angles]
def ix(r,z,i):return r*3*n+z*n+i%n
faces=[];smooth=[]
def face(v,s=False):faces.append(v);smooth.append(s)
for i in range(n):
 for z in range(2):
  if not occupied[i,z]:continue
  j=(i+1)%n
  for r in range(2):face([ix(r,z,i),ix(r,z,j),ix(r,z+1,j),ix(r,z+1,i)],True)
  if z==0 or not occupied[i,z-1]:face([ix(0,z,i),ix(0,z,j),ix(1,z,j),ix(1,z,i)])
  if z==1 or not occupied[i,z+1]:face([ix(0,z+1,i),ix(1,z+1,i),ix(1,z+1,j),ix(0,z+1,j)])
  if not occupied[(i-1)%n,z]:face([ix(0,z,i),ix(1,z,i),ix(1,z+1,i),ix(0,z+1,i)])
  if not occupied[j,z]:face([ix(0,z,j),ix(0,z+1,j),ix(1,z+1,j),ix(1,z,j)])
mesh=bpy.data.meshes.new(NAME+' Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
for p,s in zip(mesh.polygons,smooth):p.use_smooth=s
bm=bmesh.new();bm.from_mesh(mesh)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
assert all(e.is_manifold for e in bm.edges),'Nonmanifold wall'
bm.to_mesh(mesh);bm.free()
obj=bpy.data.objects.new(NAME,mesh)
bpy.data.collections['02 - Interior Architecture'].objects.link(obj)
mat=bpy.data.materials.get('Interior Walls - Warm Ivory') or bpy.data.materials.new('Interior Walls - Warm Ivory')
mat.diffuse_color=(.66,.64,.58,1);mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=mat.diffuse_color;bs.inputs['Roughness'].default_value=.65
mesh.materials.append(mat)
obj['outer_radius_m']=radius;obj['wall_thickness_m']=thickness
obj['doorway_width_m']=door_width;obj['doorway_height_m']=door_height
obj['doorway_count']=8;obj['placement']='Outer wall face tangent to inward thrust-pipe toes at lower floor'
for o in bpy.context.selected_objects:o.select_set(False)
obj.select_set(True);bpy.context.view_layer.objects.active=obj
report={'object':NAME,'radius':radius,'floor':floor,'ceiling':ceiling,'height':ceiling-floor,'doorway_bearings_deg':[math.degrees(a) for a in centers],'doorway_count':8,'doorway_width':door_width,'doorway_height':door_height,'manifold':True,'vertices':len(mesh.vertices),'faces':len(mesh.polygons)}
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/lower_wall_result.json','w') as f:json.dump(report,f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath='/media/rhy/data/OpenAirShipsBlender/AirShip - Lower Deck Circular Wall.blend')
