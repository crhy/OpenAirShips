import bpy,json,math
from mathutils import Vector
h=bpy.data.objects['Airship - Complete Exterior']
pts=[h.matrix_world@v.co for v in h.data.vertices]
near=[list(p) for p in pts if -11<p.x<0 and -6<p.y<3 and 18.02<p.z<23]
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/patio_inspect.json','w') as f:
 json.dump({'near_wall':near[::max(1,len(near)//2000)],'objects':[o.name for o in bpy.data.objects if 'table' in o.name.lower()],'seats':{o.name:[list(row) for row in o.matrix_world] for o in bpy.context.scene.objects if 'Aya' in o.name or 'Patio Chair' in o.name}},f)
