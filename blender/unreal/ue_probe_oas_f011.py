"""READ-ONLY UE probe for oas-f011: which of the 19 loose-vert objects Lvl_AirShip
actually carries, and under which exact labels. Does NOT save.

Same matching as ue_probe_oas_f009.py: exact label first (Blender name -> label:
spaces/commas/dots -> '_'), then a canon() fallback and a '___<child>' suffix count.

Run via commandlet:
  UnrealEditor-Cmd /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject \
      -ExecCmds="py <abs>/ue_probe_oas_f011.py" -nullrhi -unattended -nosplash -log
"""
import json
import os
import re
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'

NAMES = [
    'Arrival - Console | ClassicConsole_01',
    'ClassicConsole_01',
    'Dining - Chair E1 | dining_chair_02',
    'Dining - Chair E2 | dining_chair_02',
    'Dining - Chair E3 | dining_chair_02',
    'Dining - Chair E4 | dining_chair_02',
    'Dining - Chair W1 | dining_chair_02',
    'Dining - Chair W2 | dining_chair_02',
    'Dining - Chair W3 | dining_chair_02',
    'Dining - Chair W4 | dining_chair_02',
    'dining_chair_02',
    'Kitchen - Chair N1 | dining_chair_02',
    'Kitchen - Chair N2 | dining_chair_02',
    'Kitchen - Chair N3 | dining_chair_02',
    'Kitchen - Chair S1 | dining_chair_02',
    'Kitchen - Chair S2 | dining_chair_02',
    'Kitchen - Chair S3 | dining_chair_02',
    'Library - Clock | vintage_grandfather_clock_01_Body',
    'vintage_grandfather_clock_01_Body',
]

log = lambda *a: unreal.log_warning('OAS_F011_PROBE ' + ' '.join(str(x) for x in a))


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

with open(os.path.join(OUT, 'ue_actors_oas_f011.json'), 'w') as fp:
    json.dump(rows, fp, indent=1)
log('wrote %d actors to ue_actors_oas_f011.json' % len(rows))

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

log('present %d of %d; absent %d' % (len(present), len(NAMES), len(absent)))
real = [p for p in present if p['cls'] == 'StaticMeshActor' and p['mesh'] and p['exact_count'] == 1]
log('real StaticMeshActor with a mesh and an exact-1 label: %d' % len(real))
for p in present:
    log('  %-46s cls=%s exact=%d matched=%s kids=%d'
        % (p['name'][:46], p['cls'], p['exact_count'], p['matched_labels'], len(p['kids'])))
log('absent: %s' % absent)

with open(os.path.join(OUT, 'ue_present_oas_f011.json'), 'w') as fp:
    json.dump({'present': present, 'absent': absent}, fp, indent=1)
log('PROBE DONE (no save)')
unreal.SystemLibrary.quit_editor()