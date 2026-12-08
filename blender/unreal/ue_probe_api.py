"""oas-u00 API probe (no map needed): kill-Z location, WorldSettings access, lightmap/nanite/collision APIs.
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this> -nullrhi -unattended -nosplash"""
import unreal, json, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'probe3.json')
res = {}
res['classes_kill'] = [c for c in dir(unreal) if 'kill' in c.lower()]
res['classes_worldsettings'] = [c for c in dir(unreal) if 'worldsettings' in c.lower()]
res['syslib_world'] = [a for a in dir(unreal.SystemLibrary) if any(
    k in a.lower() for k in ('setting', 'kill', 'world'))]
for name in ('WorldSettings',):
    cls = getattr(unreal, name, None)
    if cls:
        try:
            cdo = unreal.get_default_object(cls)
            res[name + '_cdo'] = bool(cdo)
            res[name + '_attrs'] = [a for a in dir(cdo) if any(
                k in a.lower() for k in ('kill', 'light', 'mobility'))][:40] if cdo else []
        except Exception as e:
            res[name + '_err'] = str(e)
try:
    sm_cls = unreal.StaticMesh
    res['staticmesh_static_apis'] = [a for a in dir(sm_cls) if any(
        k in a.lower() for k in ('nanite', 'tri', 'lightmap', 'collision', 'lod'))]
except Exception as e:
    res['sm_err'] = str(e)
try:
    sc_cls = unreal.StaticMeshComponent
    res['smcomp_static_apis'] = [a for a in dir(sc_cls) if any(
        k in a.lower() for k in ('collision', 'material'))][:60]
except Exception as e:
    res['sc_err'] = str(e)
with open(OUT, 'w') as f:
    json.dump(res, f, indent=1)
unreal.log_warning('PROBE3 done -> %s' % OUT)
unreal.SystemLibrary.quit_editor()