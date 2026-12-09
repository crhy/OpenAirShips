"""READ-ONLY probe: does bmesh round-trip survive shape keys? (oas-f009)

The 386 light nonmanifold objects contain exactly 2 shape-key meshes
('Library - Horse | horse_statue_01' / Plane.140 and 'horse_statue_01' / Plane.182).
bmesh has no shape-key support, so this asks whether bm.from_mesh -> bm.to_mesh keeps
the shape keys and the vertex count. Nothing is saved.
"""
import bpy
import bmesh

TARGETS = ['Library - Horse | horse_statue_01', 'horse_statue_01']

for name in TARGETS:
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH':
        print('MISSING', name)
        continue
    me = o.data
    sk = me.shape_keys
    print('=' * 72)
    print('OBJECT: %s  mesh=%s  users=%d' % (name, me.name, me.users))
    print('  shape_keys: %s' % (sk is not None))
    if sk is not None:
        print('  key names: %s  keys=%d' % ([k.name for k in sk.key_blocks], len(sk.key_blocks)))
    print('  verts=%d  polys=%d  uv=%s' % (len(me.vertices), len(me.polygons),
                                           [u.name for u in me.uv_layers]))

    bm = bmesh.new()
    bm.from_mesh(me)
    print('  bmesh verts=%d (mesh %d)  edges=%d  faces=%d'
          % (len(bm.verts), len(me.vertices), len(bm.edges), len(bm.faces)))
    bm.free()

    tmp = me.copy()
    print('  copy has shape_keys: %s' % (tmp.shape_keys is not None))
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.to_mesh(tmp)
    bm.free()
    print('  after to_mesh: shape_keys=%s  verts=%d (was %d)  polys=%d  uv=%s'
          % (tmp.shape_keys is not None, len(tmp.vertices), len(me.vertices),
             len(tmp.polygons), [u.name for u in tmp.uv_layers]))
    if tmp.shape_keys is not None:
        print('  key names after: %s' % [k.name for k in tmp.shape_keys.key_blocks])
    bpy.data.meshes.remove(tmp)

print('PROBE SHAPKEYS DONE (read-only, nothing saved)')