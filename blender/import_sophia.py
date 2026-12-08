import bpy,json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
assert not bpy.data.collections.get('08 - Sophia - Renderpeople')
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Before Wedding Garden.blend')
before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=ROOT+'/assets/sophia/rp_sophia_animated_003_idling.fbx')
col=bpy.data.collections.new('08 - Sophia - Renderpeople');bpy.context.scene.collection.children.link(col)
added=set(bpy.data.objects)-before
for o in added:
 for c in list(o.users_collection): c.objects.unlink(o)
 col.objects.link(o)
bpy.context.scene.frame_set(1)
report=[]
for o in added:
 report.append({'name':o.name,'type':o.type,'dimensions':list(o.dimensions),'matrix':[list(r) for r in o.matrix_world],'materials':[m.name for m in o.data.materials] if o.type=='MESH' else [],'parent':o.parent.name if o.parent else None})
with open(ROOT+'/recovery_review/sophia_import.json','w') as f:json.dump(report,f,indent=2)
