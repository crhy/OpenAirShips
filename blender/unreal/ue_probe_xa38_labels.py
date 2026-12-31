"""xa38 probe: the level's actor labels around the Kitchen, so the door can be placed beside a
known-size reference that actually exists. Writes blender/unreal/out/ue_xa38_labels.json."""
import unreal
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'
log = lambda *a: unreal.log_warning('XA38LBL ' + ' '.join(str(x) for x in a))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
actors = eas.get_all_level_actors()
log('total actors %d' % len(actors))
rows = []
for a in actors:
    lbl = a.get_actor_label()
    if re.search(r'(?i)kitchen|joinery|laundry', lbl):
        bb = a.get_actor_bounds(False)
        rows.append({'label': lbl, 'class': a.get_class().get_name(),
                     'loc': [round(v, 3) for v in (a.get_actor_location().x,
                                                  a.get_actor_location().y,
                                                  a.get_actor_location().z)],
                     'size_cm': [round((bb[1].xmax - bb[0].xmin) * 100, 1),
                                 round((bb[1].ymax - bb[0].ymin) * 100, 1),
                                 round((bb[1].zmax - bb[0].zmin) * 100, 1)]})
with open(os.path.join(OUT, 'ue_xa38_labels.json'), 'w') as fh:
    json.dump(rows, fh, indent=1)
log('WROTE %d kitchen/laundry labels' % len(rows))
unreal.SystemLibrary.quit_editor()