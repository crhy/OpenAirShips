import bpy
for mn in ('Hawthorn_Bark_ukjjfgsdy','Bench','Dumbbell_Rack'):
    m=bpy.data.materials.get(mn)
    if not m: print('PB missing',mn); continue
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            im=n.image; px=list(im.pixels[:4*2000]) if im.has_data or im.size[0] else []
            try:
                im.pixels[0]; px=im.pixels[:]; k=len(px)//4; avg=[sum(px[i::4][::97])/len(px[i::4][::97]) for i in range(3)]
            except Exception as e: avg=str(e)
            print('PB',mn,n.image.name,im.filepath,im.packed_file is not None,im.size[:],im.colorspace_settings.name,avg,[l.to_socket.name for l in n.outputs[0].links])
        if n.type=='BSDF_PRINCIPLED':
            print('PB',mn,'emis',tuple(n.inputs['Emission Color'].default_value),n.inputs['Emission Strength'].default_value,[ (l.from_node.name,l.to_socket.name) for l in m.node_tree.links if l.to_node==n])
