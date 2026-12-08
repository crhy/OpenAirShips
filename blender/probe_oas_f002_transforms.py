"""READ-ONLY probe v4: transforms + mesh.users for the 40 targets, to decide whether world-space
UV baking needs single-user meshes. No saving."""
import bpy

fam = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith('Airship - '):
        continue
    if not ('Core Segment' in o.name or 'Propulsion Duct' in o.name):
        continue
    fam.setdefault(o.data.name, []).append(o)

for meshname, objs in sorted(fam.items()):
    me = bpy.data.meshes[meshname]
    print('MESH %r users=%d objects=%d' % (meshname, me.users, len(objs)))
    # local vertex bbox (mesh space)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    print('   local_bbox x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]' %
          (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    for o in sorted(objs, key=lambda x: x.name):
        loc = o.matrix_world.translation
        rot = [round(r, 4) for r in o.rotation_euler]
        sc = [round(s, 4) for s in o.scale]
        print('   OBJ %r loc=(%.2f,%.2f,%.2f) rot=%s scale=%s' % (o.name, loc.x, loc.y, loc.z, rot, sc))
print('PROBE4 DONE')