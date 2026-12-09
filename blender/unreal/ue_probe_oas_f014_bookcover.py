"""READ-ONLY UE probe for oas-f014: which of the 10 bookcover-sliver objects
Lvl_AirShip actually carries, and under which exact labels. The hull "Airship - Complete
Exterior" is NOT among the 10 and is NOT touched (entirely off-limits this round). This
probe never saves.

Same matching as ue_probe_oas_f013.py / ue_probe_oas_f012.py: exact label first (Blender
name -> label: spaces/commas/dots -> '_'), then a canon() fallback ([^0-9A-Za-z] -> '_')
and a '___<child>' suffix count. The book-cover placement names carry a ' | ' collection
separator, so their live labels are expected to be the canon form (f013: the Library -
Table Books covers matched through canon: 'Library_-_Table_Books___book_hardcover_01_cover62').

Prediction from the f013 actor dump (ue_actors_oas_f013.json, 19:35): only the two
Library - Table Books placements are in the level; the Bedroom/Quiet placements and the
two base objects are blend-only. The probe confirms and gives the exact labels + mesh
asset paths + mesh-usage counts (f013 mesh-usage check: each StaticMesh asset must be
referenced by exactly one actor before replacing it).

Run via commandlet:
  /media/rhy/data/Linux_Unreal_Engine_5.8.0/Engine/Binaries/Linux/UnrealEditor-Cmd
      /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject
      -ExecCmds="py <abs>/blender/unreal/ue_probe_oas_f014_bookcover.py" -nullrhi -unattended -nosplash -log
Writes blender/unreal/out/ue_present_oas_f014.json (+ ue_actors_oas_f014.json dump).
"""
import json
import os
import re
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'

NAMES = [
    'Bedroom One - Books | book_hardcover_01_cover62',
    'Bedroom One - Books | catalogue_hardcover_01_cover60',
    'Bedroom Two - Books | book_hardcover_01_cover62',
    'Bedroom Two - Books | catalogue_hardcover_01_cover60',
    'book_hardcover_01_cover62',
    'catalogue_hardcover_01_cover60',
    'Library - Table Books | book_hardcover_01_cover62',
    'Library - Table Books | catalogue_hardcover_01_cover60',
    'Quiet - Books | book_hardcover_01_cover62',
    'Quiet - Books | catalogue_hardcover_01_cover60',
]

log = lambda *a: unreal.log_warning('OAS_F014_PROBE ' + ' '.join(str(x) for x in a))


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

with open(os.path.join(OUT, 'ue_actors_oas_f014.json'), 'w') as fp:
    json.dump(rows, fp, indent=1)
log('wrote %d actors to ue_actors_oas_f014.json' % len(rows))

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
        # mesh-usage check (f013): how many actors reference the same StaticMesh asset
        mesh_path = roots[0]['mesh'] if roots else None
        refs = sorted({r['label'] for r in rows if mesh_path and r['mesh'] == mesh_path})
        present.append({'name': n, 'label_exact': L,
                        'exact_count': len(exact),
                        'matched_labels': sorted({r['label'] for r in roots}),
                        'kids': [r['label'] for r in kids],
                        'cls': roots[0]['cls'] if roots else None,
                        'mesh': mesh_path,
                        'mesh_refs': refs,
                        'folder': roots[0]['folder'] if roots else None})
    else:
        absent.append(n)

log('present %d of %d; absent %d' % (len(present), len(NAMES), len(absent)))
for p in present:
    log('  %-52s cls=%s exact=%d matched=%s mesh_refs=%d'
        % (p['name'][:52], p['cls'], p['exact_count'], p['matched_labels'], len(p['mesh_refs'])))
log('absent: %s' % absent)

with open(os.path.join(OUT, 'ue_present_oas_f014.json'), 'w') as fp:
    json.dump({'present': present, 'absent': absent}, fp, indent=1)
log('PROBE DONE (no save)')
unreal.SystemLibrary.quit_editor()