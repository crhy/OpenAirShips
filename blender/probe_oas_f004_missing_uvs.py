"""oas-f004 probe: census of the 122 missing_uv objects in the master. READ-ONLY (never saves).

Usage:
    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/probe_oas_f004_missing_uvs.py

For each of the 122 audit ids (blender/audit/out/oas_f004_names.json) it records: whether the
object exists, its type/parent/collections, mesh datablock and how many objects share it (the
instancing check the task brief asks for), the current UV layers, the material slots (name + link,
to prove the mesh-copy step cannot touch materials), visibility and the world bbox. Writes
blender/audit/out/probe_oas_f004.json.
"""
import bpy, json
from mathutils import Vector

NAMES = [
    'Date palm 01 - Potted edible Phoenix',
    'Date palm 02 - Potted edible Phoenix',
    'Date palm 03 - Potted edible Phoenix',
    'Date palm 04 - Potted edible Phoenix',
    'Date palm 05 - Potted edible Phoenix',
    'Date palm 06 - Potted edible Phoenix',
    'Date palm 07 - Potted edible Phoenix',
    'Date palm 08 - Potted edible Phoenix',
    'Drink - Hollow Glass Tumbler',
    'Edible wedding border - Strawberries -4.25 -1.3',
    'Edible wedding border - Strawberries -4.25 1.3',
    'Edible wedding border - Strawberries 4.25 -1.3',
    'Edible wedding border - Strawberries 4.25 1.3',
    'Grape vines - Grounded lower stems',
    'Lower Deck - Circular Interior Wall',
    'Lower Deck - Pipe Partition 01',
    'Lower Deck - Pipe Partition 02',
    'Lower Deck - Pipe Partition 03',
    'Lower Deck - Pipe Partition 04',
    'Lower Deck - Pipe Partition 05',
    'Lower Deck - Pipe Partition 06',
    'Lower Deck - Pipe Partition 07',
    'Lower Deck - Pipe Partition 08',
    'Lower Deck Glass Window 01',
    'Lower Deck Glass Window 02',
    'Lower Deck Glass Window 03',
    'Lower Deck Glass Window 04',
    'Lower Deck Glass Window 05',
    'Lower Deck Glass Window 06',
    'Lower Deck Glass Window 07',
    'Lower Deck Glass Window 08',
    'Meadow - Dense fine grass blade clusters',
    'Meadow - Organic tree and vine planting beds',
    'Meandering meadow knolls - tile path reveal',
    'Natural root flares - orchard and palms',
    'Orchard 01 - Orange tree and planter',
    'Orchard 02 - Apple tree and planter',
    'Orchard 03 - Peach tree and planter',
    'Orchard 04 - Pear tree and planter',
    'Orchard 05 - Plum tree and planter',
    'Orchard 06 - Orange tree and planter',
    'Orchard 07 - Apple tree and planter',
    'Orchard 08 - Peach tree and planter',
    'Orchard 09 - Pear tree and planter',
    'Orchard 10 - Plum tree and planter',
    'Orchard 11 - Orange tree and planter',
    'Orchard 12 - Apple tree and planter',
    'Orchard 13 - Peach tree and planter',
    'Orchard 14 - Pear tree and planter',
    'Orchard 15 - Plum tree and planter',
    'Patio Pitcher - Clear glass with handle and pouring spout',
    'Patio Pitcher - Iced tea and floating ice',
    'Pergola - Ivory wedding drapes',
    'Second Drink - Hollow Glass Tumbler',
    'Upper Deck Glass Window 01',
    'Upper Deck Glass Window 02',
    'Upper Deck Glass Window 03',
    'Upper Deck Glass Window 04',
    'Upper Deck Glass Window 05',
    'Upper Deck Glass Window 06',
    'Upper Deck Glass Window 07',
    'Upper Deck Glass Window 08',
    'Wailau - Amphitheatre Wall',
    'Wailau - Cloud 01',
    'Wailau - Cloud 02',
    'Wailau - Cloud 03',
    'Wailau - Cloud 04',
    'Wailau - Cloud 05',
    'Wailau - Cloud 06',
    'Wailau - Cloud 08',
    'Wailau - Cloud 09',
    'Wailau - Cloud 10',
    'Wailau - Cloud 11',
    'Wailau - Cloud 13',
    'Wailau - Cloud 14',
    'Wailau - Cloud 15',
    'Wailau - Cloud 16',
    'Wailau - Cloud 17',
    'Wailau - Cloud 18',
    'Wailau - Cloud 19',
    'Wailau - Cloud 21',
    'Wailau - Cloud 22',
    'Wailau - Cloud 23',
    'Wailau - Cloud 24',
    'Wailau - Cloud 25',
    'Wailau - Cloud 26',
    'Wailau - Cloud 27',
    'Wailau - Cloud 29',
    'Wailau - Cloud 30',
    'Wailau - Cloud 31',
    'Wailau - Cloud 32',
    'Wailau - Cloud 34',
    'Wailau - Cloud 35',
    'Wailau - Cloud 36',
    'Wailau - Cloud 37',
    'Wailau - Cloud 38',
    'Wailau - Cloud 39',
    'Wailau - Cloud 40',
    'Wailau - Cloud 42',
    'Wailau - Cloud 43',
    'Wailau - Cloud 44',
    'Wailau - Pacific',
    'Wailau - Plateau',
    'Wailau - Valley Floor',
    'Wailau - Waterfall 01',
    'Wailau - Waterfall 02',
    'Wailau - Waterfall 03',
    'Wailau - Waterfall 04',
    'Wailau - Waterfall 05',
    'Wailau - Waterfall 06',
    'Wailau - Waterfall 07',
    'Wailau - Waterfall 08',
    'Wailau - Waterfall 09',
    'Wailau - Waterfall 10',
    'Water feature - Clear lily pond',
    'Water feature - Dark natural pond bed',
    'Water feature - Gentle cascade 01',
    'Water feature - Gentle cascade 02',
    'Water feature - Lily pads and blossoms',
    'Water feature - River stone pond rim and cascade',
    'Wedding arbor - Trained grape vines, lobed leaves and hanging fruit',
    'Wedding grape pergola - Oak frame',
]
OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out/probe_oas_f004.json'

rows = []
shared = {}
for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        rows.append({'name': n, 'found': False})
        continue
    me = o.data
    mw = o.matrix_world
    corners = [mw @ Vector(c) for c in o.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    users = me.users if me is not None else 0
    if me is not None and users > 1:
        shared.setdefault(me.name, []).append(n)
    rows.append({
        'name': n, 'found': True, 'type': o.type,
        'parent': o.parent.name if o.parent else None,
        'collections': [c.name for c in o.users_collection],
        'mesh': me.name if me is not None else None,
        'mesh_users': users,
        'uv_layers': [u.name for u in me.uv_layers] if me is not None else [],
        'mat_slots': [(s.material.name if s.material else None, s.link)
                      for s in o.material_slots] if me is not None else [],
        'visible': bool(o.visible_get()),
        'verts': len(me.vertices) if me is not None else 0,
        'faces': len(me.polygons) if me is not None else 0,
        'world_bbox_lo': [round(x, 2) for x in lo],
        'world_bbox_hi': [round(x, 2) for x in hi],
    })

report = {
    'targets': len(NAMES),
    'found': sum(1 for r in rows if r.get('found')),
    'not_found': [r['name'] for r in rows if not r.get('found')],
    'shared_meshes': shared,
    'object_link_slots': [r['name'] for r in rows
                          if any(l == 'OBJECT' for _, l in r.get('mat_slots', []))],
    'rows': rows,
}
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE DONE: found', report['found'], '/', report['targets'],
      ', shared meshes', len(shared), ', object-link slots', len(report['object_link_slots']),
      '->', OUT)
