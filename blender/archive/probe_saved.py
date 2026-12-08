import bpy
ex=[lc.name for lc in bpy.context.view_layer.layer_collection.children if lc.exclude]
print('SV excluded',ex)
print('SV objects',len(bpy.data.objects),'images',len(bpy.data.images),'packed',sum(1 for i in bpy.data.images if i.packed_file))
for n in ('Workshop - Tool Chest','Workshop - Bench Vice','Ballonet 01 - Hydrogen Gas Cell','Salon - Sofa','Studio - Grand Piano'):
    o=bpy.data.objects.get(n); print('SV',n,o is not None, o and tuple(round(x,3) for x in o.location))
print('SV use_compress', bpy.context.preferences.filepaths.use_file_compression)
