"""Restore the two stair meshes I damaged, from the pre-damage checkpoint."""
import bpy, json, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
SRC=ROOT+'AirShip - Metric Scale.blend'
WANT=['Central Staircase - Curved Segment B Mesh','Central Staircase - Main Spiral Mesh',
      'Central Staircase - Curved Segment A Mesh']
R={'before':{},'after':{},'restored':[]}
for nm in ('Central Staircase - Curved Segment B','Central Staircase - Main Spiral'):
    o=bpy.data.objects.get(nm)
    if o: R['before'][nm]=len(o.data.polygons)

with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    avail=[m for m in src.meshes if m in WANT]
    dst.meshes=avail
R['appended']=avail

def newest(base):
    cands=[m for m in bpy.data.meshes if m.name==base or m.name.startswith(base+'.')]
    return sorted(cands, key=lambda m: m.name)[-1] if cands else None

pairs=[('Central Staircase - Curved Segment B','Central Staircase - Curved Segment B Mesh'),
       ('Central Staircase 02 - Curved Segment B','Central Staircase - Curved Segment B Mesh'),
       ('Central Staircase - Main Spiral','Central Staircase - Main Spiral Mesh'),
       ('Central Staircase 02 - Main Spiral','Central Staircase - Main Spiral Mesh')]
for obj_name, mesh_base in pairs:
    o=bpy.data.objects.get(obj_name)
    m=newest(mesh_base)
    if o and m and m is not o.data:
        o.data=m
        R['restored'].append({'obj':obj_name,'mesh':m.name,'faces':len(m.polygons)})
bpy.context.view_layer.update()
for nm in ('Central Staircase - Curved Segment B','Central Staircase - Main Spiral'):
    o=bpy.data.objects.get(nm)
    if o: R['after'][nm]=len(o.data.polygons)
with open(ROOT+'recovery_review/stair_restore.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('RESTORE OK', R['before'], '->', R['after'])
