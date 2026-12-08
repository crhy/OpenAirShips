"""Issue #24: 'Ground beneath the airship should be flat so you can walk around. I was trapped in a pond.'
A flat meadow landing field under the ship at valley-floor level with a gentle beach falloff into the
lagoon. Re-runnable."""
import bpy, bmesh, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
TOP=-399.0; R0=250.0; R1=300.0; BOT=-417.0
nm='Wailau - Landing Meadow'
old=bpy.data.objects.get(nm)
if old: bpy.data.objects.remove(old,do_unlink=True)
me=bpy.data.meshes.new(nm); bm=bmesh.new()
N=128; rings=[(0.0,TOP),(R0*0.5,TOP),(R0,TOP),(R0+20,TOP-3.0),(R0+40,TOP-10.0),(R1,BOT)]
centre=bm.verts.new((CX,CY,TOP)); prev=None; rows=[]
for r,z in rings[1:]:
    rows.append([bm.verts.new((CX+r*math.cos(2*math.pi*k/N),CY+r*math.sin(2*math.pi*k/N),z)) for k in range(N)])
for k in range(N): bm.faces.new((centre,rows[0][k],rows[0][(k+1)%N]))
for a,b in zip(rows,rows[1:]):
    for k in range(N): bm.faces.new((a[k],b[k],b[(k+1)%N],a[(k+1)%N]))
bm.normal_update()
for f in bm.faces:
    if f.normal.z<0: f.normal_flip()
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth=True
o=bpy.data.objects.new(nm,me)
mat=bpy.data.materials.get('Wailau - Valley Floor')
o.data.materials.append(mat)
bpy.data.collections['90 - Environment (Wailau Valley)'].objects.link(o)
# UV so the lawn can tile later
me.uv_layers.new(name='UVMap')
for loop in me.loops:
    v=me.vertices[loop.vertex_index].co; me.uv_layers['UVMap'].data[loop.index].uv=((v.x-CX)/10,(v.y-CY)/10)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('MEADOW ok', len(me.polygons), mat.name if mat else None)
