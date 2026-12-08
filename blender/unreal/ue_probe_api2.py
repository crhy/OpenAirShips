import unreal, json, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'probe4.json')
res = {}
res['staticmesh'] = [a for a in dir(unreal.StaticMesh) if not a.startswith('_')]
res['staticmeshcomp'] = [a for a in dir(unreal.StaticMeshComponent) if not a.startswith('_')]
res['primitivecomp'] = [a for a in dir(unreal.PrimitiveComponent) if 'collision' in a.lower()]
res['get_fns'] = [a for a in dir(unreal) if a.startswith('get_')]
res['syslib_all'] = [a for a in dir(unreal.SystemLibrary) if not a.startswith('_')]
with open(OUT, 'w') as f:
    json.dump(res, f, indent=1)
unreal.log_warning('PROBE4 done')
unreal.SystemLibrary.quit_editor()
