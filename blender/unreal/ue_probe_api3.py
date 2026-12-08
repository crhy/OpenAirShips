import unreal, json, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'probe5.json')
res = {}
cdo = unreal.get_default_object(unreal.StaticMesh)
try:
    res['isinstance_works'] = isinstance(cdo, unreal.StreamedMesh)
except Exception as e:
    res['isinstance_err'] = str(e)
c = unreal.StaticMesh
res['class_attrs'] = [a for a in dir(c) if 'super' in a.lower() or 'class' in a.lower()][:20]
try:
    sup = c.get_super()
    res['get_super'] = sup.get_name() if sup else None
except Exception as e:
    res['get_super_err'] = str(e)
try:
    res['class_of_cdo'] = cdo.get_class().get_name()
except Exception as e:
    res['class_of_err'] = str(e)
with open(OUT, 'w') as f:
    json.dump(res, f, indent=1)
unreal.log_warning('PROBE5 done')
unreal.SystemLibrary.quit_editor()
