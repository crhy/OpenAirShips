"""READ-ONLY probe v6: the 8 Thruster Pivot parents and their duct children, to explain why the
duct world centres are not a ring. No saving."""
import bpy

for i in range(1, 9):
    p = bpy.data.objects.get('Airship - Thruster Pivot %02d' % i)
    if p is None:
        print('PIVOT %02d MISSING' % i)
        continue
    loc, q, sc = p.matrix_world.decompose()
    print('PIVOT %02d %r loc=%s rot_z=%.4f scale=%s children=%s' % (
        i, p.name, tuple(round(x, 3) for x in loc), round(q.to_euler().z, 4),
        tuple(round(x, 3) for x in sc), sorted(c.name for c in p.children)))
    for c in sorted(p.children, key=lambda x: x.name):
        if c.type != 'MESH':
            continue
        clo, cq, csc = c.matrix_world.decompose()
        pts = [c.matrix_world @ v.co for v in c.data.vertices]
        xs = [q.x for q in pts]; ys = [q.y for q in pts]; zs = [q.z for q in pts]
        print('   CHILD %r local_loc=%s local_rot_z=%.4f world_rot_z=%.4f '
              'world_x[%.2f,%.2f] world_y[%.2f,%.2f] world_z[%.2f,%.2f]' % (
                  c.name, tuple(round(x, 3) for x in clo), round(c.rotation_euler.z, 4),
                  round(cq.to_euler().z, 4),
                  min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
print('PROBE6 DONE')