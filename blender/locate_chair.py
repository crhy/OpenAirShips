import bpy,json
from mathutils import Vector
names=['Deck Chair','Deck Chair.001','Deck Chair.002','Deck Aya']
report=[]
for name in names:
    o=bpy.data.objects[name]
    m=o.matrix_basis
    pts=[m@Vector(c) for c in o.bound_box]
    report.append({'name':name,'bounds':[[min(v[i] for v in pts),max(v[i] for v in pts)] for i in range(3)],'matrix':[list(r) for r in m]})
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/chair_locations.json','w') as f:json.dump(report,f,indent=2)
