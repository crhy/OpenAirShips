"""READ-ONLY UE probe for oas-f004: which actors in Lvl_AirShip carry the 122 missing_uv
hierarchies this task UV-unwraps, and under which labels. Does NOT save. Run via commandlet:
  UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_probe_oas_f004.py" -nullrhi -unattended -nosplash -log

Labels are matched exactly (Blender name -> label: spaces/commas/dots -> '_'), with a canon()
fallback and a '___<child>' suffix count, so the f003 import's child actors would be seen too.
"""
import json
import os
import re
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'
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
log = lambda *a: unreal.log_warning('OAS_F004_PROBE ' + ' '.join(str(x) for x in a))


def canon(s):
    return re.sub(r'[^0-9A-Za-z]+', '_', str(s)).strip('_')


def label(s):
    return re.sub(r'[ ,.]', '_', str(s))


eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
actors = eas.get_all_level_actors()
log('total actors %d' % len(actors))

rows = []
for a in actors:
    lbl = a.get_actor_label()
    sm = None
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        m = comp.get_editor_property('static_mesh')
        if m:
            sm = m.get_path_name()
            break
    rows.append({'label': lbl, 'folder': str(a.get_folder_path()), 'mesh': sm,
                 'cls': a.get_class().get_name()})

with open(os.path.join(OUT, 'ue_actors_oas_f004.json'), 'w') as fp:
    json.dump(rows, fp, indent=1)
log('wrote %d actors to ue_actors_oas_f004.json' % len(rows))

by_label = {r['label']: r for r in rows}
by_canon = {}
for r in rows:
    by_canon.setdefault(canon(r['label']), []).append(r)

present, absent = [], []
for n in NAMES:
    L = label(n)
    roots = [by_label[L]] if L in by_label else []
    kids = [r for r in rows if r['label'].startswith(L + '___')]
    if not roots:
        roots = by_canon.get(canon(n), [])
    if roots or kids:
        present.append({'name': n, 'label': L,
                        'roots': [r['label'] for r in roots], 'kids': [r['label'] for r in kids]})
    else:
        absent.append(n)
log('present %d of %d; absent %d' % (len(present), len(NAMES), len(absent)))
for p in present:
    log('  %-60s roots=%s kids=%s' % (p['name'], p['roots'], p['kids']))
for n in absent:
    log('  ABSENT %s' % n)
with open(os.path.join(OUT, 'ue_present_oas_f004.json'), 'w') as fp:
    json.dump({'present': present, 'absent': absent}, fp, indent=1)
log('PROBE DONE (no save)')
