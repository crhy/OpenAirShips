import bpy,json,math
h=bpy.data.objects['Airship - Complete Exterior']
vs=[h.matrix_world@v.co for v in h.data.vertices]
ids={i for i,p in enumerate(vs) if 15<p.z<23 and 7.8<math.hypot(p.x-.923723,p.y-.925320)<10.2}
faces=[p for p in h.data.polygons if all(i in ids for i in p.vertices)]
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/cutout_geometry.json','w') as f:json.dump({'verts':{i:list(vs[i]) for i in ids},'faces':[[p.index,p.material_index,list(p.vertices)] for p in faces]},f)
