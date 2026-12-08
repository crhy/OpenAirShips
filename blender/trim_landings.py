import bpy, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
R={'removed':[], 'kept':[]}
for nm in list(bpy.data.objects.keys()):
    if not nm.startswith('Stair Landing'): continue
    if 'Main Floor' in nm:
        R['kept'].append(nm); continue
    o=bpy.data.objects[nm]
    mn=o.data.name if o.data else None
    bpy.data.objects.remove(o, do_unlink=True)
    if mn:
        m=bpy.data.meshes.get(mn)
        if m and m.users==0: bpy.data.meshes.remove(m)
    R['removed'].append(nm)
with open(ROOT+'recovery_review/trim_landings.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('TRIM OK removed',len(R['removed']),'kept',len(R['kept']))
