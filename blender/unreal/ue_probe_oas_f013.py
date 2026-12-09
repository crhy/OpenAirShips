"""READ-ONLY UE probe for oas-f013: which of the 139 zeroarea-clean objects
Lvl_AirShip actually carries, and under which exact labels. The hull "Airship - Complete
Exterior" is NOT in the 139 (it is dissolve-unsafe and left entirely alone this round);
it is recorded here only as a sanity check that the probe does not touch it. This probe
never saves.

Same matching as ue_probe_oas_f012.py / ue_probe_oas_f011.py / ue_probe_oas_f009.py:
exact label first (Blender name -> label: spaces/commas/dots -> '_'), then a canon()
fallback ([^0-9A-Za-z] -> '_') and a '___<child>' suffix count. The book-cover names
carry a ' | ' collection separator, so their live labels are expected to be the canon
form (f012: the HourHand matched through canon too).

Run via commandlet:
  /media/rhy/data/Linux_Unreal_Engine_5.8.0/Engine/Binaries/Linux/UnrealEditor-Cmd
      /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject
      -ExecCmds="py <abs>/blender/unreal/ue_probe_oas_f013.py" -nullrhi -unattended -nosplash -log
Writes blender/unreal/out/ue_present_oas_f013.json (+ ue_actors_oas_f013.json dump).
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
    'Bedroom One - Books | book_hardcover_01_cover02',
    'Bedroom One - Books | book_hardcover_01_cover06',
    'Bedroom One - Books | book_hardcover_01_cover07',
    'Bedroom One - Books | book_hardcover_01_cover08',
    'Bedroom One - Books | book_hardcover_01_cover24',
    'Bedroom One - Books | book_hardcover_01_cover29',
    'Bedroom One - Books | book_hardcover_01_cover35',
    'Bedroom One - Books | book_hardcover_01_cover36',
    'Bedroom One - Books | book_hardcover_01_cover37',
    'Bedroom One - Books | book_hardcover_01_cover41',
    'Bedroom One - Books | book_hardcover_01_cover42',
    'Bedroom One - Books | book_hardcover_01_cover47',
    'Bedroom One - Books | book_hardcover_01_cover48',
    'Bedroom One - Books | book_hardcover_01_cover49',
    'Bedroom One - Books | book_hardcover_01_cover51',
    'Bedroom One - Books | book_hardcover_01_cover54',
    'Bedroom One - Books | book_hardcover_01_cover65',
    'Bedroom One - Books | book_hardcover_01_cover68',
    'Bedroom One - Books | book_hardcover_01_cover69',
    'Bedroom One - Books | book_hardcover_01_cover79',
    'Bedroom One - Books | book_hardcover_01_cover80',
    'Bedroom One - Books | book_hardcover_01_cover85',
    'Bedroom One - Books | book_hardcover_01_cover87',
    'Bedroom One - Books | catalogue_hardcover_01_cover03',
    'Bedroom One - Books | catalogue_hardcover_01_cover55',
    'Bedroom Two - Books | book_hardcover_01_cover02',
    'Bedroom Two - Books | book_hardcover_01_cover06',
    'Bedroom Two - Books | book_hardcover_01_cover07',
    'Bedroom Two - Books | book_hardcover_01_cover08',
    'Bedroom Two - Books | book_hardcover_01_cover24',
    'Bedroom Two - Books | book_hardcover_01_cover29',
    'Bedroom Two - Books | book_hardcover_01_cover35',
    'Bedroom Two - Books | book_hardcover_01_cover36',
    'Bedroom Two - Books | book_hardcover_01_cover37',
    'Bedroom Two - Books | book_hardcover_01_cover41',
    'Bedroom Two - Books | book_hardcover_01_cover42',
    'Bedroom Two - Books | book_hardcover_01_cover47',
    'Bedroom Two - Books | book_hardcover_01_cover48',
    'Bedroom Two - Books | book_hardcover_01_cover49',
    'Bedroom Two - Books | book_hardcover_01_cover51',
    'Bedroom Two - Books | book_hardcover_01_cover54',
    'Bedroom Two - Books | book_hardcover_01_cover65',
    'Bedroom Two - Books | book_hardcover_01_cover68',
    'Bedroom Two - Books | book_hardcover_01_cover69',
    'Bedroom Two - Books | book_hardcover_01_cover79',
    'Bedroom Two - Books | book_hardcover_01_cover80',
    'Bedroom Two - Books | book_hardcover_01_cover85',
    'Bedroom Two - Books | book_hardcover_01_cover87',
    'Bedroom Two - Books | catalogue_hardcover_01_cover03',
    'Bedroom Two - Books | catalogue_hardcover_01_cover55',
    'Drink - Hollow Glass Tumbler',
    'Library - Cabinet | vintage_cabinet_01_door_01',
    'Library - Cabinet | vintage_cabinet_01_door_04',
    'Library - Chess Set | board',
    'Library - Table Books | book_hardcover_01_cover02',
    'Library - Table Books | book_hardcover_01_cover06',
    'Library - Table Books | book_hardcover_01_cover07',
    'Library - Table Books | book_hardcover_01_cover08',
    'Library - Table Books | book_hardcover_01_cover24',
    'Library - Table Books | book_hardcover_01_cover29',
    'Library - Table Books | book_hardcover_01_cover35',
    'Library - Table Books | book_hardcover_01_cover36',
    'Library - Table Books | book_hardcover_01_cover37',
    'Library - Table Books | book_hardcover_01_cover41',
    'Library - Table Books | book_hardcover_01_cover42',
    'Library - Table Books | book_hardcover_01_cover47',
    'Library - Table Books | book_hardcover_01_cover48',
    'Library - Table Books | book_hardcover_01_cover49',
    'Library - Table Books | book_hardcover_01_cover51',
    'Library - Table Books | book_hardcover_01_cover54',
    'Library - Table Books | book_hardcover_01_cover65',
    'Library - Table Books | book_hardcover_01_cover68',
    'Library - Table Books | book_hardcover_01_cover69',
    'Library - Table Books | book_hardcover_01_cover79',
    'Library - Table Books | book_hardcover_01_cover80',
    'Library - Table Books | book_hardcover_01_cover85',
    'Library - Table Books | book_hardcover_01_cover87',
    'Library - Table Books | catalogue_hardcover_01_cover03',
    'Library - Table Books | catalogue_hardcover_01_cover55',
    'Lower Deck - Bedroom One Joinery',
    'Lower Deck - Bedroom Two Joinery',
    'Master Suite',
    'Patio Pitcher - Clear glass with handle and pouring spout',
    'Patio Pitcher - Iced tea and floating ice',
    'Quiet - Books | book_hardcover_01_cover02',
    'Quiet - Books | book_hardcover_01_cover06',
    'Quiet - Books | book_hardcover_01_cover07',
    'Quiet - Books | book_hardcover_01_cover08',
    'Quiet - Books | book_hardcover_01_cover24',
    'Quiet - Books | book_hardcover_01_cover29',
    'Quiet - Books | book_hardcover_01_cover35',
    'Quiet - Books | book_hardcover_01_cover36',
    'Quiet - Books | book_hardcover_01_cover37',
    'Quiet - Books | book_hardcover_01_cover41',
    'Quiet - Books | book_hardcover_01_cover42',
    'Quiet - Books | book_hardcover_01_cover47',
    'Quiet - Books | book_hardcover_01_cover48',
    'Quiet - Books | book_hardcover_01_cover49',
    'Quiet - Books | book_hardcover_01_cover51',
    'Quiet - Books | book_hardcover_01_cover54',
    'Quiet - Books | book_hardcover_01_cover65',
    'Quiet - Books | book_hardcover_01_cover68',
    'Quiet - Books | book_hardcover_01_cover69',
    'Quiet - Books | book_hardcover_01_cover79',
    'Quiet - Books | book_hardcover_01_cover80',
    'Quiet - Books | book_hardcover_01_cover85',
    'Quiet - Books | book_hardcover_01_cover87',
    'Quiet - Books | catalogue_hardcover_01_cover03',
    'Quiet - Books | catalogue_hardcover_01_cover55',
    'Quiet - Chess | board',
    'Second Drink - Hollow Glass Tumbler',
    'board',
    'book_hardcover_01_cover02',
    'book_hardcover_01_cover06',
    'book_hardcover_01_cover07',
    'book_hardcover_01_cover08',
    'book_hardcover_01_cover24',
    'book_hardcover_01_cover29',
    'book_hardcover_01_cover35',
    'book_hardcover_01_cover36',
    'book_hardcover_01_cover37',
    'book_hardcover_01_cover41',
    'book_hardcover_01_cover42',
    'book_hardcover_01_cover47',
    'book_hardcover_01_cover48',
    'book_hardcover_01_cover49',
    'book_hardcover_01_cover51',
    'book_hardcover_01_cover54',
    'book_hardcover_01_cover65',
    'book_hardcover_01_cover68',
    'book_hardcover_01_cover69',
    'book_hardcover_01_cover79',
    'book_hardcover_01_cover80',
    'book_hardcover_01_cover85',
    'book_hardcover_01_cover87',
    'catalogue_hardcover_01_cover03',
    'catalogue_hardcover_01_cover55',
    'vintage_cabinet_01_door_01',
    'vintage_cabinet_01_door_04',
]

log = lambda *a: unreal.log_warning('OAS_F013_PROBE ' + ' '.join(str(x) for x in a))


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

with open(os.path.join(OUT, 'ue_actors_oas_f013.json'), 'w') as fp:
    json.dump(rows, fp, indent=1)
log('wrote %d actors to ue_actors_oas_f013.json' % len(rows))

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

# hull record (NOT a target; must NOT be exported/reimported this round)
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
    log('  %-52s cls=%s exact=%d matched=%s kids=%d'
        % (p['name'][:52], p['cls'], p['exact_count'], p['matched_labels'], len(p['kids'])))
log('absent: %s' % absent)
log('hull (untouched this round): %s' % hull)

with open(os.path.join(OUT, 'ue_present_oas_f013.json'), 'w') as fp:
    json.dump({'present': present, 'absent': absent, 'hull': hull}, fp, indent=1)
log('PROBE DONE (no save)')
unreal.SystemLibrary.quit_editor()
