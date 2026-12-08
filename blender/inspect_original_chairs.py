import bpy,json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
with bpy.data.libraries.load(ROOT+'/air ship 30-11-24.blend',link=False) as (src,dst):
    dst.objects=[n for n in src.objects if n in ['Deck Chair','Deck Chair.001','Deck Chair.002','Deck Aya']]
report=[]
for o in dst.objects+[bpy.data.objects['Scale Reference - Aya (Seated, Sun Deck)']]:
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    report.append({'name':o.name,'bounds':[[min(v[i] for v in pts),max(v[i] for v in pts)] for i in range(3)],'matrix':[list(r) for r in o.matrix_world],'parent':o.parent.name if o.parent else None})
with open(ROOT+'/recovery_review/original_chairs.json','w') as f:json.dump(report,f,indent=2)
