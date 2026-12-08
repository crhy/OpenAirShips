import bpy, math, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender'
chair=bpy.data.objects['Sun Deck - White Plastic Patio Chair']
aya=bpy.data.objects['Scale Reference - Aya (Seated, Sun Deck)']
assert not chair.get('patio_repositioned'), 'Already repositioned; do not repeat translation'
pivot=chair.matrix_world.translation.copy()
center=Vector((.923723,.925320,pivot.z))
inward=(center-pivot).normalized()
shift=inward*1.85
turn=Matrix.Rotation(math.radians(-20),4,'Z')
transform=Matrix.Translation(pivot+shift)@turn@Matrix.Translation(-pivot)
before={o.name:[list(r) for r in o.matrix_world] for o in (chair,aya)}
for o in (chair,aya):
 o.matrix_world=transform@o.matrix_world
 o['patio_repositioned']=True
bpy.context.view_layer.update()
with open(ROOT+'/recovery_review/patio_placement.json','w') as f:
 json.dump({'rotation_degrees':-20,'translation':list(shift),'before':before,'after':{o.name:[list(r) for r in o.matrix_world] for o in (chair,aya)}},f,indent=2)
