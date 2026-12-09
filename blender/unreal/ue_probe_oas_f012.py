"""READ-ONLY UE probe for oas-f012: which of the 66 NON-HULL unapplied_transform objects
Lvl_AirShip actually carries, and under which exact labels. Also records the hull actor
("Airship - Complete Exterior") for the notes - the hull is blend-only in this task and its UE
actor must stay on the f008 mesh (f009 hull revert); this probe never saves.

Same matching as ue_probe_oas_f011.py / ue_probe_oas_f009.py: exact label first (Blender name ->
label: spaces/commas/dots -> '_'), then a canon() fallback ([^0-9A-Za-z] -> '_') and a
'___<child>' suffix count.

Run via commandlet:
  /media/rhy/data/Linux_Unreal_Engine_5.8.0/Engine/Binaries/Linux/UnrealEditor-Cmd
      /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject
      -ExecCmds="py <abs>/blender/unreal/ue_probe_oas_f012.py" -nullrhi -unattended -nosplash -log
Writes blender/unreal/out/ue_present_oas_f012.json (+ ue_actors_oas_f012.json dump).
"""
import json
import os
import re
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'

HULL = 'Airship - Complete Exterior'

NAMES = [
    'Airship - Lower Core Segment 1-02',
    'Airship - Lower Core Segment 1-03',
    'Airship - Lower Core Segment 1-04',
    'Airship - Lower Core Segment 1-05',
    'Airship - Lower Core Segment 1-06',
    'Airship - Lower Core Segment 1-07',
    'Airship - Lower Core Segment 1-08',
    'Airship - Lower Core Segment 2-02',
    'Airship - Lower Core Segment 2-03',
    'Airship - Lower Core Segment 2-04',
    'Airship - Lower Core Segment 2-05',
    'Airship - Lower Core Segment 2-06',
    'Airship - Lower Core Segment 2-07',
    'Airship - Lower Core Segment 2-08',
    'Airship - Propulsion Duct 02',
    'Airship - Propulsion Duct 03',
    'Airship - Propulsion Duct 04',
    'Airship - Propulsion Duct 05',
    'Airship - Propulsion Duct 06',
    'Airship - Propulsion Duct 07',
    'Airship - Propulsion Duct 08',
    'Airship - Sun Deck Core Segment 1-02',
    'Airship - Sun Deck Core Segment 1-03',
    'Airship - Sun Deck Core Segment 1-04',
    'Airship - Sun Deck Core Segment 1-05',
    'Airship - Sun Deck Core Segment 1-06',
    'Airship - Sun Deck Core Segment 1-07',
    'Airship - Sun Deck Core Segment 1-08',
    'Airship - Sun Deck Core Segment 2-02',
    'Airship - Sun Deck Core Segment 2-03',
    'Airship - Sun Deck Core Segment 2-04',
    'Airship - Sun Deck Core Segment 2-05',
    'Airship - Sun Deck Core Segment 2-06',
    'Airship - Sun Deck Core Segment 2-07',
    'Airship - Sun Deck Core Segment 2-08',
    'Central Staircase - Curved Segment A',
    'Central Staircase - Curved Segment B',
    'Central Staircase 02 - Curved Segment A',
    'Central Staircase 02 - Curved Segment B',
    'Central Staircase 02 - Main Spiral',
    'Drink - Ice Cube 02',
    'Drink - Ice Cube 03',
    'Drink - Ice Cube 04',
    'Library - Clock | vintage_grandfather_clock_01_HourHand',
    'Lower Deck Glass Window 01',
    'Lower Deck Glass Window 02',
    'Lower Deck Glass Window 03',
    'Lower Deck Glass Window 04',
    'Lower Deck Glass Window 05',
    'Lower Deck Glass Window 06',
    'Lower Deck Glass Window 07',
    'Lower Deck Glass Window 08',
    'Scale Reference - Aya (Seated, Sun Deck)',
    'Second Drink - Ice Cube 02',
    'Second Drink - Ice Cube 03',
    'Second Drink - Ice Cube 04',
    'Sophia - Standing friend - Renderpeople',
    'Sun Deck - White Plastic Patio Chair',
    'Upper Deck Glass Window 01',
    'Upper Deck Glass Window 02',
    'Upper Deck Glass Window 03',
    'Upper Deck Glass Window 04',
    'Upper Deck Glass Window 05',
    'Upper Deck Glass Window 06',
    'Upper Deck Glass Window 07',
    'Upper Deck Glass Window 08',
]

log = lambda *a: unreal.log_warning('OAS_F012_PROBE ' + ' '.join(str(x) for x in a))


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

with open(os.path.join(OUT, 'ue_actors_oas_f012.json'), 'w') as fp:
    json.dump(rows, fp, indent=1)
log('wrote %d actors to ue_actors_oas_f012.json' % len(rows))

by_label = {}
for r in rows:
    by_label.setdefault(r['label'], []).append(r)
by_canon = {}
for r in rows:
    by_canon.setdefault(canon(r['label']), []).append(r)

present, absent = [], []
for n in NAMES:
    L = label(n)
    exact = by_label.get(L, [])
    roots = exact if exact else by_canon.get(canon(n), [])
    kids = [r for r in rows if r['label'].startswith((exact[0]['label'] if exact else L) + '___')]
    if roots or kids:
        present.append({'name': n, 'label_exact': L,
                        'exact_count': len(exact),
                        'matched_labels': sorted({r['label'] for r in roots}),
                        'kids': [r['label'] for r in kids],
                        'cls': roots[0]['cls'] if roots else None,
                        'mesh': roots[0]['mesh'] if roots else None,
                        'folder': roots[0]['folder'] if roots else None})
    else:
        absent.append(n)

# hull record (blend-only in this task; must NOT be exported/reimported)
hull_L = label(HULL)
hull_exact = by_label.get(hull_L, [])
hull_roots = hull_exact if hull_exact else by_canon.get(canon(HULL), [])
hull = {'name': HULL, 'exact_count': len(hull_exact),
        'matched_labels': sorted({r['label'] for r in hull_roots}),
        'cls': hull_roots[0]['cls'] if hull_roots else None,
        'mesh': hull_roots[0]['mesh'] if hull_roots else None,
        'folder': hull_roots[0]['folder'] if hull_roots else None}

log('present %d of %d; absent %d' % (len(present), len(NAMES), len(absent)))
real = [p for p in present if p['cls'] == 'StaticMeshActor' and p['mesh'] and p['exact_count'] == 1]
log('real StaticMeshActor with a mesh and an exact-1 label: %d' % len(real))
for p in present:
    log('  %-46s cls=%s exact=%d matched=%s kids=%d'
        % (p['name'][:46], p['cls'], p['exact_count'], p['matched_labels'], len(p['kids'])))
log('absent: %s' % absent)
log('hull: %s' % hull)

with open(os.path.join(OUT, 'ue_present_oas_f012.json'), 'w') as fp:
    json.dump({'present': present, 'absent': absent, 'hull': hull}, fp, indent=1)
log('PROBE DONE (no save)')
unreal.SystemLibrary.quit_editor()