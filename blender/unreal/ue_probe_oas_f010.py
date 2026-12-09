"""READ-ONLY UE probe for oas-f010: which of the 133 HEAVY nonmanifold objects
Lvl_AirShip actually carries, and under which labels. Does NOT save. Run via commandlet:
  UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_probe_oas_f010.py" -nullrhi -unattended -nosplash -log

Same matching as ue_probe_oas_f009.py: labels matched exactly (Blender name -> label:
spaces/commas/dots -> '_'), with a canon() fallback and a '___<child>' suffix count.
The names come from the task's gone-ids file (133 lines, comma id intact); the full actor
dump reflects the level as it is now (post-f009 surgical import).
"""
import json
import os
import re
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'
IDS = '/home/rhy/strata-fleet/tasks/oas-f010-gone-ids.txt'

NAMES = []
for ln in open(IDS):
    ln = ln.strip()
    if ln:
        NAMES.append(ln.split(':', 1)[1] if ln.startswith('nonmanifold:') else ln)
assert len(NAMES) == 133, len(NAMES)

log = lambda *a: unreal.log_warning('OAS_F010_PROBE ' + ' '.join(str(x) for x in a))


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

with open(os.path.join(OUT, 'ue_actors_oas_f010.json'), 'w') as fp:
    json.dump(rows, fp, indent=1)
log('wrote %d actors to ue_actors_oas_f010.json' % len(rows))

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
                        'roots': [r['label'] for r in roots], 'kids': [r['label'] for r in kids],
                        'cls': roots[0]['cls'] if roots else None,
                        'mesh': roots[0]['mesh'] if roots else None})
    else:
        absent.append(n)
log('present %d of %d; absent %d' % (len(present), len(NAMES), len(absent)))
real = [p for p in present if p['cls'] == 'StaticMeshActor' and p['mesh']]
log('real StaticMeshActor with a mesh: %d' % len(real))
dup_labels = [l for l in {r['label'] for r in rows}
              if sum(1 for r in rows if r['label'] == l) > 1
              and any(p['label'] == l for p in present)]
for l in dup_labels:
    log('DUPLICATE LABEL among targets: %s' % l)
for p in present:
    log('  %-60s cls=%s roots=%s kids=%d' % (p['name'][:60], p['cls'], p['roots'], len(p['kids'])))
with open(os.path.join(OUT, 'ue_present_oas_f010.json'), 'w') as fp:
    json.dump({'present': present, 'absent': absent}, fp, indent=1)
log('PROBE DONE (no save)')
unreal.SystemLibrary.quit_editor()