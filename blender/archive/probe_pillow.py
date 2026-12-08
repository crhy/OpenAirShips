import bpy
for o in bpy.data.objects:
    if o.type!='MESH': continue
    ms=[s.material.name if s.material else '-' for s in o.material_slots]
    if any('pillow' in m.lower() for m in ms) or 'illow' in o.name:
        print('PP',o.name,'|',ms,'| par',o.parent.name if o.parent else None,'| polys',len(o.data.polygons), '| lights near', )
for m in bpy.data.materials:
    if 'pillow' in m.name.lower() and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED':
                print('PM',m.name,{k:(round(n.inputs[k].default_value,3) if not hasattr(n.inputs[k].default_value,'__len__') else tuple(round(x,2) for x in n.inputs[k].default_value)) for k in ('Emission Strength','Emission Color','Sheen Weight','Coat Weight','Transmission Weight','Subsurface Weight','Alpha')}, [ (l.from_node.type,l.to_socket.name) for l in m.node_tree.links])
