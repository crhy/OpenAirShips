import bpy, json
out = {}
for name in ('Dressing - Hollywood Vanity', 'Bedroom - Imperial Silk Rug', 'Bedroom - Eastern King Bed (blush velvet, pearl silk)'):
    ob = bpy.data.objects[name]
    counts = {}
    for p in ob.data.polygons:
        counts[p.material_index] = counts.get(p.material_index, 0) + 1
    out[name] = {'slots': [s.material.name if s.material else None for s in ob.material_slots], 'face_counts': counts}
for mn in ('IS - Vanity Bulb Glow', 'IS - Imperial Damask Rug (burgundy & gold)', 'IS - Velvet (blush champagne)'):
    m = bpy.data.materials.get(mn)
    out[mn] = None if m is None else [n.bl_idname for n in m.node_tree.nodes]
json.dump(out, open('/media/rhy/data/OpenAirShipsBlender/recovery_review/main_floor/suite_material_debug.json', 'w'), indent=1)
