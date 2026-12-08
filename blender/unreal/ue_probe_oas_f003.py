"""READ-ONLY UE probe for oas-f003: which actors in Lvl_AirShip carry the 34 prop hierarchies
this task moved, and under which labels. Does NOT save. Run via commandlet:
  -ExecCmds="py <abs>/ue_probe_oas_f003.py" -nullrhi
"""
import json
import os
import re
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'
NAMES = [
    'Bathroom Aft - Stool',
    'Bathroom Forward - Stool',
    'Bedroom One - Books',
    'Bedroom Two - Books',
    'Date palm 01 - Potted edible Phoenix',
    'Date palm 02 - Potted edible Phoenix',
    'Date palm 03 - Potted edible Phoenix',
    'Date palm 04 - Potted edible Phoenix',
    'Date palm 05 - Potted edible Phoenix',
    'Date palm 06 - Potted edible Phoenix',
    'Date palm 07 - Potted edible Phoenix',
    'Date palm 08 - Potted edible Phoenix',
    'Edible wedding border - Strawberries -4.25 -1.3',
    'Edible wedding border - Strawberries -4.25 1.3',
    'Edible wedding border - Strawberries 4.25 -1.3',
    'Edible wedding border - Strawberries 4.25 1.3',
    'Kitchen - Fruit food_pomegranate_01 0.0',
    'Kitchen - Fruit lemon -0.35',
    'Kitchen - Fruit lemon 0.2',
    'Kitchen - Lemons',
    'Library - Bust',
    'Library - Cabinet',
    'Library - Coffee Table',
    'Library - Horse',
    'Library - Pillows',
    'Library - Reading Chair West',
    'Library - Vase',
    'Lounge - Pillows',
    'Lounge - Tea',
    'Media - Coffee Table',
    'Media - Pillows',
    'Suite - Throw Pillows',
    'Water feature - Gentle cascade 01',
    'Water feature - River stone pond rim and cascade',
]
log = lambda *a: unreal.log_warning('OAS_F003_PROBE ' + ' '.join(str(x) for x in a))


def canon(s):
    return re.sub(r'[^0-9A-Za-z]+', '_', str(s)).strip('_')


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

with open(os.path.join(OUT, 'ue_actors_oas_f003.json'), 'w') as fp:
    json.dump(rows, fp, indent=1)
log('wrote %d actors to ue_actors_oas_f003.json' % len(rows))

want = {canon(n): n for n in NAMES}
hits = {}
for r in rows:
    c = canon(r['label'])
    if c in want:
        hits.setdefault(want[c], []).append((r['label'], r['folder'], r['mesh']))
log('matched touched hierarchies: %d of %d' % (len(hits), len(NAMES)))
for n in NAMES:
    got = hits.get(n)
    log('  %-46s %s' % (n, got if got else 'ABSENT'))
log('PROBE DONE (no save)')