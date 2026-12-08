"""1953 Buick Skylark Convertible (everhard, CC-BY-4.0) replaces the block car in the laundry/workshop bay."""
import bpy, math, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
GLB=ROOT+'assets/sketchfab/buick_skylark_1953/1953_buick_skylark_convertible.glb'
NAME='Laundry - 1953 Buick Skylark Convertible'
OLD='Laundry - 1963 Dodge Dart Convertible'
LD=-15.3734; LENGTH=5.35
def hier(o):
    st=[o]; out=[]
    while st:
        c=st.pop(); st.extend(c.children); out.append(c)
    return out
def pts(objs): return [o.matrix_world@v.co for o in objs if o.type=='MESH' for v in o.data.vertices]
old=bpy.data.objects.get(OLD) or bpy.data.objects.get(NAME)
col=old.users_collection[0]
P=[Vector((p.x,p.y)) for p in pts(hier(old))]
c=sum(P,Vector((0,0)))/len(P)
sxx=sum((p.x-c.x)**2 for p in P); syy=sum((p.y-c.y)**2 for p in P); sxy=sum((p.x-c.x)*(p.y-c.y) for p in P)
ang=0.5*math.atan2(2*sxy,sxx-syy)                      # long axis of the old footprint
if old.get('car_axis') is not None: ang=old['car_axis']; c=Vector(old['car_centre'])
for o in hier(old): bpy.data.objects.remove(o, do_unlink=True)
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
new=[o for o in bpy.data.objects if o not in before]
for o in new:
    for cc in list(o.users_collection): cc.objects.unlink(o)
    col.objects.link(o)
    if o.type=='MESH': o.name='Skylark | '+o.name
bpy.context.view_layer.update()
root=bpy.data.objects.new(NAME,None); col.objects.link(root)
for o in new:
    if o.parent is None: o.parent=root
bpy.context.view_layer.update()
V=pts(new)
lo=Vector([min(p[i] for p in V) for i in range(3)]); hi=Vector([max(p[i] for p in V) for i in range(3)])
ext=hi-lo; long_i=0 if ext.x>ext.y else 1
s=LENGTH/ext[long_i]
mid=(lo+hi)/2
# car's own long axis to world angle `ang`, centred on the old footprint, tyres on the deck
base_rot=0.0 if long_i==0 else -math.pi/2
M=Matrix.Translation((c.x,c.y,LD))@Matrix.Rotation(ang+base_rot,4,'Z')@Matrix.Scale(s,4)@Matrix.Translation((-mid.x,-mid.y,-lo.z))
root.matrix_world=M
root['car_axis']=ang; root['car_centre']=[c.x,c.y]
root['credit']='1953 Buick Skylark Convertible by everhard (Sketchfab), CC-BY-4.0'
bpy.context.view_layer.update()
V=pts(new)
print('SKYLARK OK scale %.5f size'%s,[round(max(p[i] for p in V)-min(p[i] for p in V),2) for i in range(3)],'faces',sum(len(o.data.polygons) for o in new if o.type=='MESH'),'zmin',round(min(p.z for p in V),4))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
