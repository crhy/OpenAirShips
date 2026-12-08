import bpy,json
from mathutils import Vector
r={}
for o in bpy.context.scene.objects:
 if o.name.startswith('Central Staircase'):
  r[o.name]={'verts':[list(o.matrix_world@v.co) for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],'slots':[p.material_index for p in o.data.polygons]}
h=bpy.data.objects['Airship - Complete Exterior']
tile=[p for p in h.data.polygons if p.material_index==0]
r['tile']={'verts':[list(h.matrix_world@h.data.vertices[i].co) for i in sorted({i for p in tile for i in p.vertices})], 'faces':[[list(h.matrix_world@h.data.vertices[i].co) for i in p.vertices] for p in tile]}
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/stair_alignment_geometry.json','w') as f:json.dump(r,f)
