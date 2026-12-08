import bpy, bmesh

bm = bmesh.new()
vs = [bm.verts.new(c) for c in [(0, 0, 0), (1, 0, 0), (1, 1, 0)]]
f = bm.faces.new(vs)

try:
    f2 = bm.faces.new(list(reversed(vs)))
    print('T1 reversed faces.new OK, faces now:', len(bm.faces))
    for e in bm.edges:
        print('  T1 edge faces:', len(e.link_faces))
except Exception as e:
    print('T1 reversed faces.new FAIL:', e)
bm.free()

bm2 = bmesh.new()
vs2 = [bm2.verts.new(c) for c in [(0, 0, 0), (1, 0, 0), (1, 1, 0)]]
f3 = bm2.faces.new(vs2)
orig_ids = {x.index for x in vs2}
ret = bmesh.ops.duplicate(bm2, geom=[f3])
print('T2 dup ret keys:', sorted(ret.keys()))
nf = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMFace)]
print('T2 dup faces:', len(nf))
for x in nf:
    print('  shared verts with orig:', sum(1 for vv in x.verts if vv.index in orig_ids), '/', len(x.verts))
b = sum(1 for e in bm2.edges if len(e.link_faces) == 1)
w = sum(1 for e in bm2.edges if len(e.link_faces) == 2)
i = sum(1 for e in bm2.edges if len(e.link_faces) > 2)
print('T2 census after dup (b,w,i):', b, w, i, 'verts:', len(bm2.verts))

bmesh.ops.remove_doubles(bm2, verts=bm2.verts[:], dist=1e-6)
b = sum(1 for e in bm2.edges if len(e.link_faces) == 1)
w = sum(1 for e in bm2.edges if len(e.link_faces) == 2)
i = sum(1 for e in bm2.edges if len(e.link_faces) > 2)
print('T3 census after dup+merge (b,w,i):', b, w, i, 'faces:', len(bm2.faces), 'verts:', len(bm2.verts))
bm2.free()
print('done')