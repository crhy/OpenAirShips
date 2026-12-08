import bpy, json
ob = bpy.data.objects['Upper Deck Glass Window 01']
out = {'mods': [(m.type, getattr(m, 'thickness', None), getattr(m, 'offset', None)) for m in ob.modifiers], 'mats': []}
for m in ob.data.materials:
    d = {'name': m.name, 'method': getattr(m, 'surface_render_method', None), 'thickness_mode': getattr(m, 'thickness_mode', None),
         'use_raytrace_refraction': getattr(m, 'use_raytrace_refraction', None), 'nodes': []}
    for n in m.node_tree.nodes:
        d['nodes'].append((n.bl_idname, {i.name: (list(i.default_value) if hasattr(i.default_value, '__len__') else i.default_value)
                                         for i in n.inputs if hasattr(i, 'default_value') and not i.is_linked and i.name in
                                         ('Base Color', 'Roughness', 'Transmission Weight', 'IOR', 'Alpha', 'Metallic')}))
    out['mats'].append(d)
json.dump(out, open('/media/rhy/data/OpenAirShipsBlender/recovery_review/main_floor/glass_material.json', 'w'), indent=1, default=str)
