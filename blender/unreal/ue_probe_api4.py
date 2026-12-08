import unreal, json, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'probe6.json')
res = {}
cdo = unreal.get_default_object(unreal.StaticMeshActor)
res['actor'] = [a for a in dir(cdo) if not a.startswith('_')]
with open(OUT, 'w') as f:
    json.dump(res, f, indent=1)
unreal.log_warning('PROBE6 done')
unreal.SystemLibrary.quit_editor()
