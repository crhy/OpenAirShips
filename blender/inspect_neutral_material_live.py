import bpy, json
m = bpy.data.materials['Exterior - Original Neutral Finish.001']
out = {'diffuse': list(m.diffuse_color), 'nodes': []}
for n in m.node_tree.nodes:
    ins = {}
    for i in n.inputs:
        if i.is_linked: ins[i.name] = 'LINKED'
        elif hasattr(i, 'default_value'):
            v = i.default_value
            try: v = list(v)
            except TypeError: pass
            ins[i.name] = v
    out['nodes'].append({'name': n.name, 'type': n.bl_idname, 'inputs': ins})
out['links'] = [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in m.node_tree.links]
json.dump(out, open('/media/rhy/data/OpenAirShipsBlender/recovery_review/neutral_material.json', 'w'), indent=1, default=str)
