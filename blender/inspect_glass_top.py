import bpy,json
r={}
for label in ['Upper','Lower']:
 o=bpy.data.objects[label+' Deck Glass Window 01'];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 r[label]={'base_y':(min(v.co.y for v in o.data.vertices),max(v.co.y for v in o.data.vertices)),'evaluated_y':(min(v.co.y for v in me.vertices),max(v.co.y for v in me.vertices)),'mods':[(m.name,m.type,m.thickness,m.offset,m.use_even_offset) for m in o.modifiers if m.type=='SOLIDIFY'],'highest':[(list(v.co),list(v.normal)) for v in sorted(me.vertices,key=lambda v:v.co.y)[-8:]]}
 ev.to_mesh_clear()
json.dump(r,open('/media/rhy/data/OpenAirShipsBlender/recovery_review/glass_top_diagnostic.json','w'),indent=2)
