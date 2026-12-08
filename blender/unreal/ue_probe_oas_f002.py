"""READ-ONLY UE probe for oas-f002: which actors in Lvl_AirShip carry the hull core segments
and propulsion ducts, and in which folders. Does NOT save. Run via commandlet:
  -ExecCmds="py <abs>/ue_probe_oas_f002.py" -nullrhi
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
log = lambda *a: unreal.log_warning('OAS_F002_PROBE ' + ' '.join(str(x) for x in a))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
actors = eas.get_all_level_actors()
log('total actors %d' % len(actors))

folders = {}
matches = []
ps = 0
for a in actors:
    f = str(a.get_folder_path())
    folders[f] = folders.get(f, 0) + 1
    lbl = a.get_actor_label()
    if 'PlayerStart' in lbl or 'PlayerStart' in f:
        ps += 1
    if ('Core Segment' in lbl or 'Propulsion Duct' in lbl or 'Complete Exterior' in lbl
            or 'Core_Segment' in lbl or 'Propulsion_Duct' in lbl):
        sm = None
        for comp in a.get_components_by_class(unreal.StaticMeshComponent):
            m = comp.get_editor_property('static_mesh')
            if m:
                sm = m.get_path_name()
                break
        o, e = a.get_actor_bounds(False)
        matches.append((lbl, f, sm, round(o.x), round(o.y), round(o.z)))

log('playerstart-ish actors: %d' % ps)
log('folder counts: %s' % sorted(folders.items()))
log('matched actors: %d' % len(matches))
for lbl, f, sm, x, y, z in sorted(matches):
    log('  %r folder=%r mesh=%s centre=(%d,%d,%d)' % (lbl, f, sm, x, y, z))
log('PROBE DONE (no save)')