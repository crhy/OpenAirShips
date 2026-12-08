"""oas-f004: UV-unwrap the 122 missing_uv objects (the most visible major family left after
oas-f002 cleared the 40 hull segments).

Run ONCE from CURRENT (the master); re-running from the output is refused:
    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/fix_oas_f004_missing_uvs.py

What it does (the proven oas-f002 recipe, minus the duct repair this task does not need):
every one of the 122 objects - the Wailau valley backdrop (52), the Lower/Upper Deck glass
windows (16), the Lower Deck walls and pipe partitions (9), the Orchard trees and planters (15),
the date palms (8), the water feature (6), the edible strawberry border (4) and the 12 singles -
gets its own mesh copy first (`o.data = o.data.copy()`, because shared datablocks would hand the
instances the wrong world-space UVs), then two UV layers, exactly like f002:

  - 'UVMap': world-space dominant-axis box projection at the hull sun-deck tile scale
    (1 UV unit = 3.2 m, phase 0.923723 / 0.925320 / 0.0 - the formula texture_sundeck.py applies
    to Airship - Complete Exterior). The hull-adjacent objects (the glass windows, the pipe
    partitions, the circular interior wall) therefore tile consistently with the adjacent hull
    UVs, and the projection reduces exactly to the hull formula on hull-aligned surfaces.
  - 'Lightmap': the same projection at 1 UV unit = 1 m (the oas-f001 convention), so no object
    can trade a missing_uv major for a lightmap_uv major (the audit flags <2 UV layers).

Materials are untouched: the mesh copy carries the same material list, and the script asserts the
material slots (name + link) are identical before and after the swap. Nothing else about the
geometry or the transforms changes, so no other audit check can move.

Saves next to CURRENT as "AirShip - oas-f004 missing uvs.blend" (never overwrites the master).
"""
import bpy, json, os, re

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
OUT_BLEND = ROOT + 'AirShip - oas-f004 missing uvs.blend'
REPORT = ROOT + 'recovery_review/oas_f004_missing_uvs.json'

CX, CY = 0.923723, 0.925320
PHASE = (CX, CY, 0.0)
TILE_M = 3.2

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

targets = []
missing = []
for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None or o.type != 'MESH':
        missing.append(n)
    else:
        targets.append(o)
assert not missing, 'targets missing from the scene: %s' % missing
assert len(targets) == 122, len(targets)
assert all(len(o.data.uv_layers) == 0 for o in targets), \
    'targets already carry UV layers - run from CURRENT, not from the output'


def world_uv(p, wn, scale):
    ax = max(range(3), key=lambda i: abs(wn[i]))
    i, j = [k for k in range(3) if k != ax]
    return ((p[i] - PHASE[i]) * scale, (p[j] - PHASE[j]) * scale)


report = {'targets': len(targets), 'objects': {}, 'families': {}, 'shared_mesh_copies': 0}

for o in sorted(targets, key=lambda x: x.name):
    me_src = o.data
    users_before = me_src.users
    if users_before > 1:
        report['shared_mesh_copies'] += 1
    slots_before = [(s.material.name if s.material else None, s.link) for s in o.material_slots]

    me = me_src.copy()
    o.data = me

    slots_after = [(s.material.name if s.material else None, s.link) for s in o.material_slots]
    assert slots_before == slots_after, 'material slots changed on %s: %s -> %s' % (
        o.name, slots_before, slots_after)

    base = me.uv_layers.new(name='UVMap')
    light = me.uv_layers.new(name='Lightmap')
    mw = o.matrix_world
    umin = vmin = 1e18
    umax = vmax = -1e18
    for poly in me.polygons:
        wn = (mw.to_3x3() @ poly.normal).normalized()
        for li in poly.loop_indices:
            wp = mw @ me.vertices[me.loops[li].vertex_index].co
            u, v = world_uv(wp, wn, 1.0 / TILE_M)
            base.data[li].uv = (u, v)
            light.data[li].uv = world_uv(wp, wn, 1.0)
            umin = min(umin, u); umax = max(umax, u)
            vmin = min(vmin, v); vmax = max(vmax, v)
    me.update()

    assert [u.name for u in me.uv_layers] == ['UVMap', 'Lightmap'], o.name
    report['objects'][o.name] = {
        'verts': len(me.vertices), 'faces': len(me.polygons),
        'mesh_users_before': users_before,
        'uv_u': [round(umin, 2), round(umax, 2)],
        'uv_v': [round(vmin, 2), round(vmax, 2)],
        'materials': [m.name if m else None for m in me.materials],
    }

    fam = re.sub(r'\s+\d\d$', '', o.name)
    fam = re.sub(r'\s+\d+(?!.*\d)', '', fam) if re.match(r'^(Date palm|Orchard)\s+\d', fam) else fam
    f = report['families'].setdefault(fam, {'objects': 0, 'verts': 0, 'faces': 0})
    f['objects'] += 1
    f['verts'] += len(me.vertices)
    f['faces'] += len(me.polygons)

assert sum(f['objects'] for f in report['families'].values()) == 122
assert all(len(bpy.data.objects[n].data.uv_layers) == 2 for n in NAMES)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, 'w') as fh:
    json.dump(report, fh, indent=1)

print('FIX OK ->', OUT_BLEND)
print('objects:', len(report['objects']), 'shared-mesh copies:', report['shared_mesh_copies'])
print('families:', json.dumps(report['families'], indent=1))
print('REPORT ->', REPORT)
